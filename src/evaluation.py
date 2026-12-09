"""Ocena odpowiedzi asystenta: zgodność wyniku z wzorcem i wierność liczb w interpretacji."""

import base64
import json
import math
import re
from typing import Any

import numpy as np
import pandas as pd

from src.code_execution import ExecutionResult

KINDS = ("scalar", "text", "mapping", "chart", "unanswerable")
UNANSWERABLE_PREFIX = "NIE_MOZNA"
ABSOLUTE_TOLERANCE = 0.0051  # dopuszcza zaokrąglenie wyniku do dwóch miejsc
RELATIVE_TOLERANCE = 1e-4
NUMBER = re.compile(r"(?<![\w.,])-?\d+(?:[  ]\d{3})*(?:[.,]\d+)?")


def grade(expected: ExecutionResult | None, actual: ExecutionResult | None, kind: str, *,
          ordered: bool = False, chart_types: tuple[str, ...] = ()) -> tuple[bool, str]:
    """Zwróć (czy poprawne, powód). ``expected`` pochodzi z kodu wzorcowego."""
    if kind not in KINDS:
        raise ValueError(f"Nieznany rodzaj zadania: {kind}")
    if actual is None or not actual.ok:
        return False, "kod nie wykonał się"
    if kind == "unanswerable":
        refused = isinstance(actual.value, str) and actual.value.strip().upper().startswith(UNANSWERABLE_PREFIX)
        return refused, "poprawna odmowa" if refused else "brak odmowy: wynik policzony z niewłaściwych danych"
    if kind == "chart":
        trace = figure_trace_type(actual.figure_json)
        if trace is None:
            return False, "brak wykresu `fig`"
        if chart_types and trace not in chart_types:
            return False, f"typ wykresu „{trace}” zamiast {'/'.join(chart_types)}"
        want = _as_mapping(expected) if expected is not None and expected.ok else None
        if want:
            plotted = figure_values(actual.figure_json)
            target = sorted(float(v) for v in want.values())
            if len(plotted) != len(target) or any(not _same_value(a, b) for a, b in zip(target, sorted(plotted))):
                return False, "wykres właściwego typu, ale z innymi wartościami niż wzorzec"
        return True, "wykres właściwego typu"
    if kind == "mapping":
        return _compare_mapping(expected, actual, ordered=ordered)
    want, got = _single(expected), _single(actual)
    if got is _MANY:
        return False, "wynik nie jest pojedynczą wartością"
    same = _same_value(want, got)
    return same, "zgodny z wzorcem" if same else f"oczekiwano {want!r}, otrzymano {got!r}"


def figure_trace_type(figure_json: str | None) -> str | None:
    if not figure_json:
        return None
    try:
        data = json.loads(figure_json).get("data") or []
    except (json.JSONDecodeError, AttributeError):
        return None
    return str(data[0].get("type", "scatter")) if data else None


def figure_values(figure_json: str | None) -> list[float]:
    """Wartości liczbowe pierwszej serii wykresu (oś wartości), także z zapisu binarnego Plotly."""
    try:
        trace = json.loads(figure_json or "")["data"][0]
    except (json.JSONDecodeError, KeyError, IndexError, TypeError):
        return []
    for axis in ("x", "y") if trace.get("orientation") == "h" else ("y", "x"):
        raw = trace.get(axis)
        if isinstance(raw, dict) and "bdata" in raw:
            raw = np.frombuffer(base64.b64decode(raw["bdata"]), dtype=raw.get("dtype", "f8")).tolist()
        if isinstance(raw, list) and raw and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in raw):
            return [float(v) for v in raw]
    return []


_MANY = object()


def _single(result: ExecutionResult) -> Any:
    """Pojedyncza wartość wyniku; toleruje jednoelementowe Series/DataFrame/dict/listę."""
    value = result.value
    if result.kind == "scalar":
        return value
    if result.kind in ("series", "dataframe"):
        return value.iloc[0] if result.kind == "series" and len(value) == 1 else (
            value.iat[0, 0] if result.kind == "dataframe" and value.shape == (1, 1) else _MANY)
    if isinstance(value, dict) and len(value) == 1:
        return next(iter(value.values()))
    if isinstance(value, list) and len(value) == 1:
        return value[0]
    return _MANY


def _as_mapping(result: ExecutionResult) -> dict[str, Any] | None:
    """Sprowadź wynik do słownika grupa → wartość, jeśli jego postać na to pozwala."""
    value = result.value
    if result.kind == "series":
        return {_key(k): v for k, v in value.items()}
    if result.kind == "dataframe":
        default_index = isinstance(value.index, pd.RangeIndex)
        # Indeks bez nazwy po sortowaniu (np. reset_index().sort_values().head())
        # to tylko numery wierszy, a para kolumn to nadal grupa → wartość.
        # (Po przejściu przez JSON indeks bywa typu object, więc sprawdzane są same wartości.)
        row_numbers = default_index or (
            value.index.name is None and all(str(v).lstrip("-").isdigit() for v in value.index))
        if value.shape[1] == 1 and not default_index:
            return {_key(k): v for k, v in value.iloc[:, 0].items()}
        if value.shape[1] == 2 and row_numbers:
            return {_key(k): v for k, v in zip(value.iloc[:, 0], value.iloc[:, 1])}
        return None
    if isinstance(value, dict):
        return {_key(k): v for k, v in value.items()}
    return None


def _compare_mapping(expected, actual, *, ordered: bool) -> tuple[bool, str]:
    want, got = _as_mapping(expected), _as_mapping(actual)
    if want is None:
        raise ValueError("Kod wzorcowy zadania typu mapping musi zwracać Series lub dict.")
    if got is None:
        return False, "wynik nie ma postaci grupa → wartość"
    if set(want) != set(got):
        missing, extra = sorted(set(want) - set(got))[:5], sorted(set(got) - set(want))[:5]
        return False, f"inne grupy (brakuje: {missing}, nadmiarowe: {extra})"
    wrong = [key for key in want if not _same_value(want[key], got[key])]
    if wrong:
        key = wrong[0]
        return False, f"inna wartość dla „{key}”: oczekiwano {want[key]!r}, otrzymano {got[key]!r}"
    if ordered and list(want) != list(got):
        return False, "poprawne wartości w złej kolejności"
    return True, "zgodny z wzorcem"


def _key(key: Any) -> str:
    number = _to_number(key)
    if number is not None and float(number).is_integer():
        return str(int(number))
    return str(key).strip()


def _to_number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(str(value).strip().replace(",", "."))
    except ValueError:
        return None


def _same_value(want: Any, got: Any) -> bool:
    if want is None or (isinstance(want, float) and math.isnan(want)):
        return got is None or (isinstance(got, float) and math.isnan(got))
    if isinstance(want, bool) or isinstance(got, bool):
        return want == got
    a = _to_number(want) if isinstance(want, (int, float)) else None
    if a is not None:
        b = _to_number(got)
        return b is not None and abs(a - b) <= max(ABSOLUTE_TOLERANCE, RELATIVE_TOLERANCE * abs(a))
    text = str(got).strip().casefold()
    for suffix in (" 00:00:00", "t00:00:00"):  # data zwrócona jako znacznik czasu
        text = text.removesuffix(suffix)
    return str(want).strip().casefold() == text


# --- Wierność liczb w interpretacji (heurystyka wykrywania halucynacji) ---

def numbers_in_text(text: str) -> list[tuple[float, int]]:
    """Liczby z tekstu jako (wartość, liczba miejsc po przecinku); obsługuje zapis polski."""
    found = []
    for match in NUMBER.finditer(text or ""):
        raw = match.group().replace(" ", "").replace(" ", "").replace(",", ".")
        decimals = len(raw.split(".")[1]) if "." in raw else 0
        found.append((float(raw), decimals))
    return found


def result_numbers(result: ExecutionResult) -> list[float]:
    values: list[float] = []

    def collect(item: Any) -> None:
        if isinstance(item, bool) or item is None:
            return
        if isinstance(item, (int, float)):
            if math.isfinite(item):
                values.append(float(item))
        elif isinstance(item, str):
            values.extend(number for number, _ in numbers_in_text(item))
        elif isinstance(item, dict):
            for key, value in item.items():
                collect(key)
                collect(value)
        elif isinstance(item, (list, tuple)):
            for value in item:
                collect(value)

    value = result.value
    if result.kind in ("series", "dataframe"):
        frame = value.to_frame() if result.kind == "series" else value
        collect([str(c) for c in frame.columns])
        collect([i if isinstance(i, (int, float)) else str(i) for i in frame.index])
        collect(frame.to_numpy(dtype=object).tolist())
    else:
        collect(value)
    return values


def number_faithfulness(interpretation: str, result: ExecutionResult, *, context: str = "",
                        extra: tuple[float, ...] = ()) -> tuple[float | None, list[str]]:
    """Odsetek liczb z interpretacji, które da się wyprowadzić z wyniku.

    Liczba jest uznana, gdy po zaokrągleniu do tej samej precyzji równa się
    wartości z wyniku (także jako procent ×100), z pytania albo z ``extra``
    (np. liczba wierszy). Całkowite 0–10 pomijamy: to zwykle liczebniki w
    zdaniu. Zwraca (odsetek albo None, gdy brak liczb; lista liczb bez pokrycia).
    Heurystyka nie wykryje błędnego opisu poprawnej liczby.
    """
    allowed = result_numbers(result) + [n for n, _ in numbers_in_text(context)] + list(extra)
    checked, unsupported = 0, []
    for number, decimals in numbers_in_text(interpretation):
        if decimals == 0 and 0 <= abs(number) <= 10:
            continue
        checked += 1
        step = 0.5 * 10 ** -decimals + 1e-9
        if not any(abs(abs(value) * scale - abs(number)) <= step for value in allowed for scale in (1, 100)):
            unsupported.append(f"{number:.{decimals}f}")
    return (None if not checked else (checked - len(unsupported)) / checked), unsupported
