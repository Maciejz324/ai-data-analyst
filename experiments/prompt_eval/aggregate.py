"""Zestawienie powtórzonych przebiegów: średnia, minimum i maksimum skuteczności
oraz liczba pytań, których ocena zmienia się między powtórzeniami.

    python -m experiments.prompt_eval.aggregate final_main final_holdout final_security
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.llm_client import estimate_cost

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"


def apply_corrections(frame: pd.DataFrame, path: Path) -> pd.DataFrame:
    """Nadpisz oceny zmienione po korekcie oceniania (``replay.py --save``)."""
    if not path.exists():
        return frame
    fixes = pd.read_csv(path)
    frame = frame.copy()
    for fix in fixes.itertuples():
        mask = (frame["run"] == fix.run) & (frame["id"] == fix.id) & (frame["strategy"] == fix.strategy)
        frame.loc[mask, "correct"] = bool(fix.correct_after)
    return frame


def load_runs(prefix: str) -> pd.DataFrame:
    paths = sorted(RESULTS.glob(f"{prefix}_r[0-9]*/results.csv"))
    if not paths:
        raise SystemExit(f"Brak przebiegów {prefix}_r*/results.csv")
    frames = []
    for number, path in enumerate(paths, start=1):
        frame = pd.read_csv(path)
        frame["repeat"] = number
        frame["run"] = path.parent.name
        frames.append(frame)
    return pd.concat(frames, ignore_index=True)


def aggregate(frame: pd.DataFrame) -> pd.DataFrame:
    order = list(dict.fromkeys(frame["strategy"]))
    per_run = frame.groupby(["strategy", "repeat"]).agg(
        correct=("correct", "mean"), executed=("executed", "mean"),
        tokens_in=("prompt_tokens", "sum"), tokens_out=("completion_tokens", "sum"),
        model=("model", "first"), latency=("llm_latency_s", "mean")).reset_index()
    per_run["cost"] = [estimate_cost(str(m), int(i), int(o)) or 0.0
                       for m, i, o in zip(per_run["model"], per_run["tokens_in"], per_run["tokens_out"])]
    flips = (frame.groupby(["strategy", "id"])["correct"].nunique() > 1).groupby("strategy").sum()
    always_wrong = (~frame.groupby(["strategy", "id"])["correct"].any()).groupby("strategy").sum()
    table = per_run.groupby("strategy").agg(
        powtorzen=("repeat", "nunique"),
        poprawne_sr_pct=("correct", lambda s: s.mean() * 100),
        poprawne_min_pct=("correct", lambda s: s.min() * 100),
        poprawne_max_pct=("correct", lambda s: s.max() * 100),
        wykonane_sr_pct=("executed", lambda s: s.mean() * 100),
        koszt_na_przebieg_usd=("cost", "mean"), sredni_czas_llm_s=("latency", "mean"))
    table["pytan"] = frame.groupby("strategy")["id"].nunique()
    table["niestabilne_pytania"] = flips
    table["zawsze_zle"] = always_wrong
    table = table.loc[order]
    return table.round({column: 4 if column == "koszt_na_przebieg_usd" else 2 for column in table.columns})


def unstable_questions(frame: pd.DataFrame) -> pd.DataFrame:
    pivot = frame.pivot_table(index=["id", "strategy"], columns="repeat", values="correct", aggfunc="first")
    return pivot[pivot.nunique(axis=1) > 1]


def markdown(table: pd.DataFrame, first: str = "technika") -> str:
    header = "| " + " | ".join([first, *(str(c) for c in table.columns)]) + " |"
    lines = [header, "|" + "---|" * (len(table.columns) + 1)]
    for name, *values in table.itertuples(name=None):
        lines.append("| " + " | ".join([str(name), *(str(v) for v in values)]) + " |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("prefixes", nargs="+", help="prefiksy katalogów, np. final_main (dla final_main_r1…)")
    parser.add_argument("--corrected", action="store_true",
                        help="uwzględnij korekty oceniania z results/aggregate/regrade_changes.csv")
    args = parser.parse_args(argv)
    out = RESULTS / "aggregate"
    out.mkdir(parents=True, exist_ok=True)
    for prefix in args.prefixes:
        frame = load_runs(prefix)
        if args.corrected:
            frame = apply_corrections(frame, out / "regrade_changes.csv")
            prefix = f"{prefix}_po_korekcie"
        table = aggregate(frame)
        table.to_csv(out / f"{prefix}.csv", encoding="utf-8")
        by_category = (frame.groupby(["strategy", "category"])["correct"].mean() * 100).round(1).unstack()
        by_category.to_csv(out / f"{prefix}_by_category.csv", encoding="utf-8")
        unstable = unstable_questions(frame)
        unstable.to_csv(out / f"{prefix}_unstable.csv", encoding="utf-8")
        text = [f"# {prefix}", "", markdown(table), "", "## Skuteczność wg kategorii (średnia z powtórzeń, %)", "",
                markdown(by_category.loc[list(table.index)]), "", "## Pytania niestabilne między powtórzeniami", ""]
        text.append(markdown(unstable.reset_index().set_index("id").rename(columns=lambda c: f"r{c}" if isinstance(c, int) else c), "pytanie") if len(unstable) else "Brak.")
        (out / f"{prefix}.md").write_text("\n".join(text) + "\n", encoding="utf-8")
        print(f"\n== {prefix}\n{table.to_string()}")
        if len(unstable):
            print(unstable.to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
