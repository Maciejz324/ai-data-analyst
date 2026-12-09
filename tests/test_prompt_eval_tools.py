import pandas as pd
import pytest

from experiments.prompt_eval.aggregate import aggregate, unstable_questions
from experiments.prompt_eval.judge import judge_message, judge_record, parse_verdict
from src.llm_client import ScriptedClient


def record(**extra):
    source = "Pytanie: Ile?\n\nLiczba wierszy w zbiorze: 3\n\n<kod>\nresult = 3\n</kod>\n\n<wynik>\n3\n</wynik>"
    base = {"id": "q1", "dataset": "d", "category": "c", "strategy": "zero_shot", "correct": True,
            "question": "Ile?", "interpretation": "Są 3.", "faithfulness": 1.0, "_run": "r",
            "steps": [{"name": "interpretacja", "messages": [{"role": "user", "content": source}]}]}
    return base | extra


def test_judge_message_mirrors_interpreter_input_and_marks_chart():
    message = judge_message(record())
    assert "<wynik>\n3\n</wynik>" in message and "Wykres pod odpowiedzią: nie" in message
    assert "<objasnienie>\nSą 3.\n</objasnienie>" in message
    assert judge_message(record(interpretation=None)) is None
    assert judge_message(record(steps=[])) is None


def test_parse_verdict_validates_scale():
    verdict = parse_verdict('Ocena: {"wiernosc": 2, "bez_zmyslen": 1, "bez_przyczynowosci": 2, "jasnosc": 2, '
                            '"uzasadnienie": "ok"}')
    assert verdict["bez_zmyslen"] == 1
    with pytest.raises(ValueError):
        parse_verdict('{"wiernosc": 3, "bez_zmyslen": 1, "bez_przyczynowosci": 2, "jasnosc": 2}')
    with pytest.raises(ValueError):
        parse_verdict("brak oceny")


def test_judge_record_scores():
    client = ScriptedClient(['{"wiernosc": 2, "bez_zmyslen": 2, "bez_przyczynowosci": 2, "jasnosc": 1, '
                             '"uzasadnienie": "okrężnie"}'])
    row = judge_record(client, record())
    assert row["suma"] == 7 and row["jasnosc"] == 1 and row["run"] == "r"


def test_aggregate_counts_unstable_questions():
    rows = []
    for repeat, flips in ((1, True), (2, False), (3, True)):
        for qid, correct in (("a", True), ("b", flips), ("c", False)):
            rows.append({"strategy": "s", "repeat": repeat, "id": qid, "correct": correct, "executed": True,
                         "prompt_tokens": 1000, "completion_tokens": 100, "model": "gpt-4o-mini",
                         "llm_latency_s": 1.0, "category": "k"})
    frame = pd.DataFrame(rows)
    table = aggregate(frame)
    assert table.loc["s", "niestabilne_pytania"] == 1 and table.loc["s", "zawsze_zle"] == 1
    assert table.loc["s", "poprawne_min_pct"] == pytest.approx(33.333, abs=0.01)
    assert table.loc["s", "poprawne_max_pct"] == pytest.approx(66.667, abs=0.01)
    assert list(unstable_questions(frame).index) == [("b", "s")]


def test_apply_corrections_overrides_only_listed_answers(tmp_path):
    from experiments.prompt_eval.aggregate import apply_corrections

    frame = pd.DataFrame({"run": ["a_r1", "a_r1", "a_r2"], "id": ["q1", "q2", "q1"],
                          "strategy": ["s", "s", "s"], "correct": [False, False, False]})
    path = tmp_path / "fixes.csv"
    path.write_text("run,id,strategy,correct_before,correct_after,reason\na_r1,q1,s,False,True,ok\n")
    fixed = apply_corrections(frame, path)
    assert fixed["correct"].tolist() == [True, False, False]
    assert apply_corrections(frame, tmp_path / "brak.csv") is frame
