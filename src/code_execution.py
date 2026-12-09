"""Wykonanie kodu LLM w osobnym procesie z limitem czasu i zasobów.

Warstwy ochrony: (1) walidacja AST z ``src.code_validation``, (2) proces
potomny ``python -I`` bez zmiennych środowiskowych rodzica (w tym bez klucza
API), z ograniczonym ``__builtins__``, (3) limit czasu, a na systemach POSIX
również limity CPU, pamięci i zapisu plików. To nie jest izolacja na poziomie
kontenera: do publicznego wdrożenia potrzebna byłaby dodatkowo izolacja sieci.
"""

from dataclasses import dataclass
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from typing import Any

import pandas as pd

from src.code_validation import validate_code

RUNNER = Path(__file__).with_name("sandbox_runner.py")
DEFAULT_TIMEOUT = 15.0
MEMORY_LIMIT_BYTES = 3 * 1024**3
MAX_OUTPUT_BYTES = 8_000_000


@dataclass
class ExecutionResult:
    """Wynik uruchomienia kodu; ``value`` to skalar, Series, DataFrame, dict lub lista."""

    ok: bool
    stage: str = "wykonanie"  # "walidacja" albo "wykonanie"
    kind: str = "none"
    value: Any = None
    rows: int | None = None
    truncated: bool = False
    figure_json: str | None = None
    stdout: str = ""
    error: str | None = None
    note: str | None = None
    duration_s: float = 0.0

    def as_text(self, max_chars: int = 3000) -> str:
        """Skrót wyniku do promptów weryfikacji i interpretacji."""
        if not self.ok:
            return f"BŁĄD ({self.stage}): {self.error}"
        if self.kind == "none":
            text = "None"
        elif self.kind in ("dataframe", "series"):
            text = self.value.head(40).to_string()
            if self.rows is not None and self.rows > 40:
                text += f"\n… (łącznie wierszy: {self.rows})"
        elif self.kind == "json":
            text = json.dumps(self.value, ensure_ascii=False)
        else:
            text = str(self.value)
        if self.figure_json:
            text += "\n[utworzono wykres `fig`]"
        return text if len(text) <= max_chars else text[:max_chars] + " …[ucięto]"


def execute_code(code: str, df: pd.DataFrame, *, timeout: float = DEFAULT_TIMEOUT) -> ExecutionResult:
    """Zwaliduj i wykonaj kod na kopii ``df``. Nigdy nie rzuca wyjątku z kodu LLM."""
    problems = validate_code(code)
    if problems:
        return ExecutionResult(ok=False, stage="walidacja", error="\n".join(problems))
    started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="analiza_") as workdir:
        df.to_pickle(Path(workdir) / "df.pkl")
        (Path(workdir) / "code.py").write_text(code, encoding="utf-8")
        try:
            completed = subprocess.run(  # noqa: S603 - stały interpreter i skrypt, bez powłoki
                [sys.executable, "-I", "-B", str(RUNNER), workdir],
                capture_output=True, timeout=timeout, cwd=workdir,
                env=_child_environment(), preexec_fn=_limits(timeout), check=False,
            )
        except subprocess.TimeoutExpired:
            return ExecutionResult(ok=False, error=f"Przekroczono limit czasu {timeout:g} s.",
                                   duration_s=time.perf_counter() - started)
    duration = time.perf_counter() - started
    if len(completed.stdout) > MAX_OUTPUT_BYTES:
        return ExecutionResult(ok=False, error="Wynik przekracza limit rozmiaru.", duration_s=duration)
    try:
        payload = json.loads(completed.stdout.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        detail = completed.stderr.decode("utf-8", errors="replace").strip().splitlines()[-1:] or ["brak szczegółów"]
        return ExecutionResult(
            ok=False, duration_s=duration,
            error=f"Proces analizy zakończył się nieoczekiwanie (kod {completed.returncode}): {detail[0][:300]}",
        )
    if not payload.get("ok"):
        return ExecutionResult(ok=False, error=payload.get("error", "Nieznany błąd."),
                               stdout=payload.get("stdout", ""), duration_s=duration)
    kind, value, rows, truncated = _deserialize(payload["result"])
    return ExecutionResult(
        ok=True, kind=kind, value=value, rows=rows, truncated=truncated,
        figure_json=payload.get("figure"), stdout=payload.get("stdout", ""),
        note=payload.get("note"), duration_s=duration,
    )


def _deserialize(result: dict) -> tuple[str, Any, int | None, bool]:
    kind = result["kind"]
    if kind in ("dataframe", "series"):
        frame = pd.DataFrame(result["data"], columns=result["columns"], index=result["index"])
        if result.get("default_index"):
            frame = frame.reset_index(drop=True)
        else:
            frame.index.name = result.get("index_name")
        value = frame.iloc[:, 0] if kind == "series" else frame
        return kind, value, result["rows"], result["truncated"]
    return kind, result.get("value"), None, False


def _child_environment() -> dict[str, str]:
    keep = ("PATH", "SYSTEMROOT", "TEMP", "TMP", "LANG", "LC_ALL")
    env = {name: os.environ[name] for name in keep if name in os.environ}
    env.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", PYTHONIOENCODING="utf-8")
    return env


def _limits(timeout: float):
    if os.name != "posix":
        return None

    def apply() -> None:  # pragma: no cover - wykonywane w procesie potomnym
        import resource

        cpu = int(timeout) + 2
        resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu))
        resource.setrlimit(resource.RLIMIT_AS, (MEMORY_LIMIT_BYTES, MEMORY_LIMIT_BYTES))
        resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))

    return apply
