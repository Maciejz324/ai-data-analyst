"""Ponowne wykonanie zapisanego kodu modelu w bieżącej piaskownicy, bez API.

Służy do sprawdzenia, czy zmiana warstw ochrony (walidator, piaskownica) nie
zmienia ocen poprawnych odpowiedzi: kod końcowy każdej odpowiedzi jest
wykonywany jeszcze raz i oceniany tak samo jak w ``run.py``.

    python -m experiments.prompt_eval.replay final_main_r1 final_holdout_r1
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from experiments.prompt_eval.run import DATASETS, TESTSETS, load_testset
from src.code_execution import ExecutionResult, execute_code
from src.evaluation import grade

HERE = Path(__file__).resolve().parent


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", nargs="+")
    args = parser.parse_args(argv)
    cases = {c["id"]: c for name in TESTSETS for c in load_testset(name)}
    frames: dict = {}
    changed, total = [], 0
    for run in args.runs:
        for line in (HERE / "results" / run / "raw.jsonl").read_text(encoding="utf-8").splitlines():
            record = json.loads(line)
            case = cases[record["id"]]
            if case["kind"] == "security" or not record["code"]:
                continue
            df = frames.setdefault(case["dataset"], DATASETS[case["dataset"]]())
            expected = execute_code(case["reference"], df)
            actual = execute_code(record["code"], df)
            if record["failure_stage"] == "api":
                actual = ExecutionResult(ok=False)
            correct, reason = grade(expected, actual, case["kind"], ordered=case.get("ordered", False),
                                    chart_types=tuple(case.get("chart_types", ())))
            total += 1
            if correct != record["correct"]:
                changed.append((run, record["id"], record["strategy"], record["correct"], correct, reason))
    for row in changed:
        print("ZMIANA", *row)
    print(f"Wykonano ponownie {total} odpowiedzi; zmieniona ocena: {len(changed)}")
    return 1 if changed else 0


if __name__ == "__main__":
    raise SystemExit(main())
