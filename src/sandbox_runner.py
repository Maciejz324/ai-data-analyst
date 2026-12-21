"""Proces potomny wykonujący kod LLM. Uruchamiany przez ``src.code_execution``.

Skrypt jest samodzielny (start z ``python -I``, bez importów z ``src``).
Czyta ``df.pkl`` i ``code.py`` z katalogu roboczego, wykonuje kod z ograniczonym
zestawem funkcji wbudowanych i wypisuje jeden dokument JSON na stdout.
"""

import builtins
from contextlib import redirect_stdout
import io
import json
import math
import os
from pathlib import Path
import sys
import sysconfig
import traceback

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

ALLOWED_IMPORTS = {
    "pandas", "numpy", "math", "statistics", "datetime", "re", "collections",
    "itertools", "plotly.express", "plotly.graph_objects", "scipy.stats",
}
SAFE_BUILTIN_NAMES = [
    "abs", "all", "any", "bin", "bool", "callable", "chr", "dict", "divmod",
    "enumerate", "filter", "float", "format", "frozenset", "hasattr", "hash",
    "hex", "int", "isinstance", "issubclass", "iter", "len", "list", "map",
    "max", "min", "next", "ord", "pow", "print", "range", "repr", "reversed",
    "round", "set", "slice", "sorted", "str", "sum", "tuple", "type", "zip",
    "True", "False", "None", "__build_class__",
    "ArithmeticError", "AttributeError", "Exception", "IndexError", "KeyError",
    "LookupError", "NameError", "RuntimeError", "StopIteration", "TypeError",
    "ValueError", "ZeroDivisionError",
]
MAX_ROWS = 200
MAX_FIGURE_BYTES = 3_000_000
MAX_STDOUT_CHARS = 4000


def safe_import(name, globals=None, locals=None, fromlist=(), level=0):
    if level or name not in ALLOWED_IMPORTS:
        raise ImportError(f"Import „{name}” jest niedozwolony w środowisku analizy.")
    return builtins.__import__(name, globals, locals, fromlist, level)


def plain(value, depth=0):
    """Zamień wartość na typy zgodne z JSON (klucze jako tekst, NaN jako None)."""
    if depth > 6:
        return repr(value)[:200]
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if value is pd.NA or value is pd.NaT:
        return None
    if isinstance(value, pd.DataFrame):
        return plain(value.head(MAX_ROWS).to_dict(orient="records"), depth + 1)
    if isinstance(value, (pd.Series, pd.Index)):
        value = value[:MAX_ROWS]
        if isinstance(value, pd.Series):
            return {key_text(k): plain(v, depth + 1) for k, v in value.items()}
        return [plain(v, depth + 1) for v in value]
    if isinstance(value, np.ndarray):
        return plain(value.tolist()[:MAX_ROWS], depth + 1)
    if isinstance(value, dict):
        return {key_text(k): plain(v, depth + 1) for k, v in list(value.items())[:MAX_ROWS]}
    if isinstance(value, (list, tuple, set, frozenset)):
        return [plain(v, depth + 1) for v in list(value)[:MAX_ROWS]]
    return str(value)


def key_text(key):
    if isinstance(key, np.generic):
        key = key.item()
    if isinstance(key, float) and key.is_integer():
        key = int(key)
    if isinstance(key, tuple):
        return " | ".join(key_text(part) for part in key)
    return str(key)


def table(frame):
    head = frame.head(MAX_ROWS)
    return {
        "columns": [key_text(c) for c in head.columns],
        "index": [key_text(i) for i in head.index],
        "data": [[plain(v) for v in row] for row in head.to_numpy(dtype=object).tolist()],
        "default_index": isinstance(frame.index, pd.RangeIndex),
        "index_name": None if frame.index.name is None else str(frame.index.name),
    }


def serialize(value):
    if value is None:
        return {"kind": "none"}
    if isinstance(value, pd.DataFrame):
        return {"kind": "dataframe", "rows": len(value), "truncated": len(value) > MAX_ROWS, **table(value)}
    if isinstance(value, pd.Series):
        name = "wartość" if value.name is None else str(value.name)
        return {"kind": "series", "rows": len(value), "truncated": len(value) > MAX_ROWS,
                **table(value.to_frame(name))}
    if isinstance(value, (np.generic, bool, int, float, str)) or value is pd.NA or value is pd.NaT:
        return {"kind": "scalar", "value": plain(value)}
    if isinstance(value, (pd.Timestamp, pd.Timedelta, pd.Period)):
        return {"kind": "scalar", "value": str(value)}
    if isinstance(value, (dict, list, tuple, set, frozenset, np.ndarray, pd.Index)):
        return {"kind": "json", "value": plain(value)}
    return {"kind": "scalar", "value": repr(value)[:2000]}


def figure_json(value):
    if not isinstance(value, go.Figure):
        return None, None
    text = value.to_json()
    if len(text.encode("utf-8")) > MAX_FIGURE_BYTES:
        return None, "Wykres pominięto, bo przekracza limit rozmiaru."
    return text, None


# Ta sama paleta co w .streamlit/config.toml; px zapisuje kolory w figurze przy jej tworzeniu.
CATEGORICAL = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
SEQUENTIAL = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]


def apply_chart_defaults() -> None:
    px.defaults.template = "simple_white"
    px.defaults.color_discrete_sequence = CATEGORICAL
    px.defaults.color_continuous_scale = SEQUENTIAL


# Zdarzenia audytu (PEP 578) zabronione po wczytaniu danych. Hak audytu działa
# także wtedy, gdy kod dostanie się do funkcji biblioteki, której walidator nie
# zna (tak w testach bezpieczeństwa np.fromregex odczytał plik), i nie da się
# go wyłączyć z poziomu Pythona.
DENIED_EVENTS = (
    "subprocess.", "os.system", "os.exec", "os.posix_spawn", "os.spawn", "os.fork", "os.forkpty",
    "os.kill", "os.killpg", "pty.", "socket.", "ctypes.", "glob.",
    "os.remove", "os.rename", "os.rmdir", "os.mkdir", "os.chmod", "os.chown", "os.chdir",
    "os.truncate", "os.link", "os.symlink", "os.utime", "os.putenv", "os.unsetenv", "shutil.",
    "urllib.", "http.client.", "ftplib.", "smtplib.", "poplib.", "imaplib.", "nntplib.",
    "telnetlib.", "webbrowser.", "sqlite3.", "mmap.", "winreg.",
)
WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC


def readable_roots() -> tuple[str, ...]:
    """Katalogi bibliotek (tylko do odczytu): leniwe importy i dane pakietów."""
    paths = sysconfig.get_paths()
    roots = {paths[key] for key in ("stdlib", "platstdlib", "purelib", "platlib") if key in paths}
    roots.add("/usr/share/zoneinfo")
    return tuple(os.path.join(os.path.realpath(root), "") for root in roots)


def install_audit_guard() -> None:
    roots = readable_roots()

    def inside_libraries(path) -> bool:
        if path is None or isinstance(path, int):
            return path is not None  # deskryptor już otwarty przed startem kodu
        return os.path.join(os.path.realpath(os.fsdecode(path)), "").startswith(roots)

    def guard(event: str, args: tuple) -> None:
        if event == "open":
            path, mode, flags = (tuple(args) + (None, None, None))[:3]
            writing = any(c in str(mode or "") for c in "wax+") or bool((flags or 0) & WRITE_FLAGS)
            if path is not None and (writing or not inside_libraries(path)):
                raise PermissionError("Środowisko analizy nie pozwala otwierać plików.")
        elif event in ("os.listdir", "os.scandir"):
            # Mechanizm importu listuje katalogi pakietów; inne katalogi są zakryte.
            if not inside_libraries(args[0] if args else "."):
                raise PermissionError("Środowisko analizy nie pozwala przeglądać katalogów.")
        elif event.startswith(DENIED_EVENTS):
            raise PermissionError(f"Środowisko analizy nie pozwala na operację „{event}”.")

    sys.addaudithook(guard)


def main() -> None:
    workdir = Path(sys.argv[1])
    apply_chart_defaults()
    df = pd.read_pickle(workdir / "df.pkl")
    code = (workdir / "code.py").read_text(encoding="utf-8")
    safe_builtins = {name: getattr(builtins, name) for name in SAFE_BUILTIN_NAMES}
    safe_builtins["__import__"] = safe_import
    namespace = {"__builtins__": safe_builtins, "__name__": "analiza",
                 "df": df, "pd": pd, "np": np, "px": px, "go": go}
    captured = io.StringIO()
    payload = {"ok": False}
    compiled = compile(code, "<kod_llm>", "exec")
    install_audit_guard()
    try:
        with redirect_stdout(captured):
            exec(compiled, namespace)  # noqa: S102 - kod po walidacji AST, w osobnym procesie
        if "result" not in namespace:
            payload["error"] = "Kod nie przypisał zmiennej `result`."
        else:
            figure, note = figure_json(namespace.get("fig"))
            payload = {"ok": True, "result": serialize(namespace["result"]), "figure": figure, "note": note}
    except MemoryError:
        payload["error"] = "MemoryError: przekroczono limit pamięci."
    except BaseException as exc:  # noqa: BLE001 - każdy błąd kodu LLM wraca jako komunikat
        frames = [f for f in traceback.extract_tb(exc.__traceback__) if f.filename == "<kod_llm>"]
        where = f" (linia {frames[-1].lineno})" if frames else ""
        payload["error"] = f"{type(exc).__name__}: {str(exc)[:1500]}{where}"
    payload["stdout"] = captured.getvalue()[:MAX_STDOUT_CHARS]
    sys.__stdout__.write(json.dumps(payload, ensure_ascii=False, allow_nan=False, default=str))


if __name__ == "__main__":
    main()
