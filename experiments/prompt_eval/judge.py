"""Ocena interpretacji przez drugi model językowy (LLM-as-judge).

Sędzia dostaje dokładnie ten sam materiał, który widział model piszący
interpretację (pytanie, kod, wynik, informacja o wykresie), oraz samą
interpretację, i ocenia ją w czterech kryteriach w skali 0–2
(``judge_prompt.md``). Sędzią jest inny, większy model niż oceniany, żeby
ograniczyć skłonność modelu do wysokiego oceniania własnych tekstów.

To ocena automatyczna, nie ludzka: przypadki sporne (ocena poniżej 2 albo
rozbieżność z heurystyką wierności liczb) trafiają do ``disputed.md`` do
ręcznego przejrzenia.

    python -m experiments.prompt_eval.judge final_main_r1 final_holdout_r1 --model gpt-4.1
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re

import pandas as pd

from src.llm_client import LLMError, OpenAIClient, estimate_cost

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
CRITERIA = ("wiernosc", "bez_zmyslen", "bez_przyczynowosci", "jasnosc")
CHART_MARK = "Pod odpowiedzią wyświetla się wykres"
JUDGE_PROMPT = (HERE / "judge_prompt.md").read_text(encoding="utf-8")


def interpretation_input(record: dict) -> str | None:
    """Wiadomość, którą dostał model piszący interpretację (bez promptu systemowego)."""
    for step in record.get("steps", []):
        if step["name"] == "interpretacja":
            return step["messages"][-1]["content"]
    return None


def judge_message(record: dict) -> str | None:
    source = interpretation_input(record)
    if source is None or not record.get("interpretation"):
        return None
    chart = "tak" if CHART_MARK in source else "nie"
    return (f"<material>\n{source}\n\nWykres pod odpowiedzią: {chart}\n</material>\n\n"
            f"<objasnienie>\n{record['interpretation']}\n</objasnienie>")


def parse_verdict(text: str) -> dict:
    match = re.search(r"\{.*\}", text or "", re.S)
    if not match:
        raise ValueError(f"brak JSON w odpowiedzi sędziego: {text[:200]!r}")
    verdict = json.loads(match.group(0))
    for key in CRITERIA:
        value = int(verdict[key])
        if value not in (0, 1, 2):
            raise ValueError(f"ocena {key}={value} poza skalą")
        verdict[key] = value
    verdict["uzasadnienie"] = str(verdict.get("uzasadnienie", ""))
    return verdict


def judge_record(client, record: dict) -> dict | None:
    message = judge_message(record)
    if message is None:
        return None
    response = client.complete([{"role": "system", "content": JUDGE_PROMPT},
                                {"role": "user", "content": message}], max_tokens=300)
    verdict = parse_verdict(response.text)
    return {
        "run": record.get("_run"), "id": record["id"], "dataset": record["dataset"],
        "category": record["category"], "strategy": record["strategy"], "correct": record["correct"],
        **{key: verdict[key] for key in CRITERIA},
        "suma": sum(verdict[key] for key in CRITERIA),
        "heurystyka_wiernosci": record.get("faithfulness"),
        "uzasadnienie": verdict["uzasadnienie"], "question": record["question"],
        "interpretation": record["interpretation"],
        "judge_model": response.model, "prompt_tokens": response.prompt_tokens,
        "completion_tokens": response.completion_tokens,
    }


def disputed_markdown(rows: list[dict]) -> str:
    lines = ["# Interpretacje sporne", "",
             "Ocena poniżej 2 w którymkolwiek kryterium albo rozbieżność z heurystyką wierności liczb. "
             "Interpretacje napisał model oceniany, oceny i uzasadnienia model-sędzia.", ""]
    for row in rows:
        heur = row["heurystyka_wiernosci"]
        lines += [f"## {row['run']} · {row['id']} · {row['strategy']}", "",
                  f"**Pytanie:** {row['question']}", "", f"**Interpretacja:** {row['interpretation']}", "",
                  "**Oceny:** " + ", ".join(f"{k} {row[k]}" for k in CRITERIA)
                  + f" · heurystyka liczb: {'—' if heur is None else round(heur, 2)}", "",
                  f"**Uzasadnienie sędziego:** {row['uzasadnienie']}", "",
                  "**Weryfikacja ręczna:** _do uzupełnienia_", ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", nargs="+", help="katalogi w results/ z plikiem raw.jsonl")
    parser.add_argument("--model", default="gpt-4.1", help="model sędziego (domyślnie gpt-4.1)")
    parser.add_argument("--label", default="judge", help="katalog wyników w results/")
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args(argv)

    records = []
    for run in args.runs:
        for line in (RESULTS / run / "raw.jsonl").read_text(encoding="utf-8").splitlines():
            records.append({**json.loads(line), "_run": run})
    client = OpenAIClient(model=args.model)

    def work(record):
        try:
            return judge_record(client, record)
        except (LLMError, ValueError, KeyError, json.JSONDecodeError) as exc:
            print(f"pominięto {record['_run']} {record['id']} {record['strategy']}: {exc}")
            return None

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        rows = [row for row in pool.map(work, records) if row is not None]
    out = RESULTS / args.label
    out.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame(rows)
    frame.to_csv(out / "judgements.csv", index=False, encoding="utf-8")
    frame["zbior"] = frame["run"].str.replace(r"_r\d+$", "", regex=True)
    summary = frame.groupby(["zbior", "strategy"], sort=False).agg(
        n=("id", "size"), **{f"{key}_sr": (key, "mean") for key in CRITERIA},
        suma_sr=("suma", "mean"), pelne_8_pkt_pct=("suma", lambda s: (s == 8).mean() * 100)).round(2)
    summary.to_csv(out / "summary.csv", encoding="utf-8")
    disputed = frame[(frame[list(CRITERIA)] < 2).any(axis=1)
                     | ((frame["heurystyka_wiernosci"].fillna(1) < 1) & (frame["wiernosc"] == 2))]
    (out / "disputed.md").write_text(disputed_markdown(disputed.to_dict("records")), encoding="utf-8")
    cost = estimate_cost(args.model, int(frame["prompt_tokens"].sum()), int(frame["completion_tokens"].sum()))
    (out / "metadata.json").write_text(json.dumps({
        "runs": args.runs, "judge_model_requested": args.model,
        "judge_model_reported": sorted(frame["judge_model"].unique().tolist()),
        "judged": len(frame), "skipped_or_without_interpretation": len(records) - len(frame),
        "cost_usd": cost, "prompt": JUDGE_PROMPT,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(summary.to_string())
    print(f"\nSpornych: {len(disputed)} · koszt ≈ {cost} USD · wyniki: {out.relative_to(HERE.parent.parent)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
