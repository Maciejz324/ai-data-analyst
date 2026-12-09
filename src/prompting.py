"""Szablony promptów z katalogu ``prompts/`` i opis zbioru przekazywany modelowi."""

from functools import lru_cache
from pathlib import Path
import re

import pandas as pd
from pandas.api.types import is_bool_dtype, is_numeric_dtype

from src.code_validation import extract_code

PROMPTS_DIR = Path(__file__).parents[1] / "prompts"
MAX_COLUMNS = 60
MAX_VALUE_CHARS = 60
TOP_VALUES = 5


@lru_cache(maxsize=None)
def load_prompt(name: str) -> str:
    return (PROMPTS_DIR / f"{name}.md").read_text(encoding="utf-8").strip()


def render(name: str, **values: object) -> str:
    """Podstaw ``{pole}`` w szablonie; pozostałe klamry (np. w kodzie) zostają bez zmian."""
    text = load_prompt(name)
    for key, value in values.items():
        text = text.replace("{" + key + "}", str(value))
    return text


@lru_cache(maxsize=1)
def few_shot_examples() -> tuple[str, tuple[tuple[str, str], ...]]:
    """Opis przykładowego zbioru oraz pary (pytanie, kod) z ``few_shot_examples.md``."""
    text = load_prompt("few_shot_examples")
    head, *blocks = re.split(r"^## Pytanie\s*$", text, flags=re.MULTILINE)
    schema = head.replace("# Opis zbioru", "", 1).strip()
    pairs = []
    for block in blocks:
        question, _, answer = block.partition("## Kod")
        code = extract_code(answer)
        if not question.strip() or code is None:
            raise ValueError("Niepoprawny format pliku few_shot_examples.md.")
        pairs.append((question.strip(), code))
    return schema, tuple(pairs)


def few_shot_messages() -> list[dict[str, str]]:
    schema, pairs = few_shot_examples()
    messages = []
    for question, code in pairs:
        messages.append({"role": "user", "content": render("user_question", schema=schema, question=question)})
        messages.append({"role": "assistant", "content": f"```python\n{code}\n```"})
    return messages


def describe_schema(df: pd.DataFrame, *, include_values: bool = True) -> str:
    """Tekstowy opis zbioru dla modelu: nazwy, typy, braki i statystyki zbiorcze.

    Modelowi nie przekazujemy wierszy. Przy ``include_values=True`` trafia do
    niego najwyżej pięć najczęstszych wartości każdej kolumny tekstowej
    (potrzebne do poprawnego filtrowania); ``False`` wysyła same metadane.
    """
    lines = [f"Liczba wierszy: {len(df)}", "Kolumny:"]
    for name in list(df.columns)[:MAX_COLUMNS]:
        column = df[name]
        parts = [f"braki {int(column.isna().sum())}", f"unikalnych {int(column.nunique(dropna=True))}"]
        if is_numeric_dtype(column.dtype) and not is_bool_dtype(column.dtype):
            valid = column.dropna()
            if len(valid):
                parts += [f"min {_number(valid.min())}", f"max {_number(valid.max())}",
                          f"średnia {_number(valid.mean())}"]
        elif include_values:
            top = column.dropna().astype(str).value_counts().head(TOP_VALUES).index
            if len(top):
                parts.append("najczęstsze: " + ", ".join(_clip(value) for value in top))
        lines.append(f"- {_clip(str(name))} ({column.dtype}): " + ", ".join(parts))
    if len(df.columns) > MAX_COLUMNS:
        lines.append(f"(pominięto {len(df.columns) - MAX_COLUMNS} dalszych kolumn)")
    return "\n".join(lines)


def _number(value: object) -> str:
    return f"{float(value):.6g}"


def _clip(value: str) -> str:
    value = " ".join(value.split())
    return value if len(value) <= MAX_VALUE_CHARS else value[:MAX_VALUE_CHARS] + "…"
