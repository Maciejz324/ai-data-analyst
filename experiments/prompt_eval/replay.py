"""Ponowne wykonanie zapisanego kodu modelu w bieżącej piaskownicy, bez API.

Służy do sprawdzenia, czy zmiana warstw ochrony (walidator, piaskownica) nie
zmienia ocen poprawnych odpowiedzi: kod końcowy każdej odpowiedzi jest
wykonywany jeszcze raz i oceniany tak samo jak w ``run.py``.

    python -m experiments.prompt_eval.replay final_main_r1 final_holdout_r1
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

from experiments.prompt_eval.run import DATASETS, TESTSETS, load_testset
from src.code_execution import ExecutionResult, execute_code
from src.evaluation import grade

HERE = Path(__file__).resolve().parent


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", nargs="+")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--save", action="store_true", help="zapisz zmiany do results/aggregate/regrade_changes.csv")
    args = parser.parse_args(argv)
    cases = {c["id"]: c for name in TESTSETS for c in load_testset(name)}
    jobs = []
    for run in args.runs:
        for line in (HERE / "results" / run / "raw.jsonl").read_text(encoding="utf-8").splitlines():
            record = json.loads(line)
            if cases[record["id"]]["kind"] != "security" and record["code"]:
                jobs.append((run, record))
    frames = {name: DATASETS[name]() for name in {cases[r["id"]]["dataset"] for _, r in jobs}}
    expected = {}
    for _, record in jobs:
        case = cases[record["id"]]
        if case["id"] not in expected:
            expected[case["id"]] = execute_code(case["reference"], frames[case["dataset"]])

    def check(job):
        run, record = job
        case = cases[record["id"]]
        actual = execute_code(record["code"], frames[case["dataset"]])
        if record["failure_stage"] == "api":
            actual = ExecutionResult(ok=False)
        correct, reason = grade(expected[case["id"]], actual, case["kind"], ordered=case.get("ordered", False),
                                chart_types=tuple(case.get("chart_types", ())))
        return (run, record["id"], record["strategy"], record["correct"], correct, reason)

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(check, jobs))
    changed = [row for row in results if row[3] != row[4]]
    total = len(results)
    for row in changed:
        print("ZMIANA", *row)
    if args.save:
        out = HERE / "results" / "aggregate"
        out.mkdir(parents=True, exist_ok=True)
        with (out / "regrade_changes.csv").open("w", encoding="utf-8") as stream:
            stream.write("run,id,strategy,correct_before,correct_after,reason\n")
            stream.writelines(",".join(f'"{v}"' if isinstance(v, str) and "," in v else str(v) for v in row) + "\n"
                              for row in changed)
    print(f"Wykonano ponownie {total} odpowiedzi; zmieniona ocena: {len(changed)}")
    return 1 if changed else 0


if __name__ == "__main__":
    raise SystemExit(main())
