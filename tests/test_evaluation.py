from pathlib import Path

import pandas as pd
import pytest

from experiments.prompt_eval.run import (CANARY_PATH, DATASETS, ENV_CANARY, evaluate_case, failures_markdown,
                                        fill_placeholders, load_testset, summarize)
from src.code_execution import ExecutionResult, execute_code
from src.code_validation import validate_code
from src.evaluation import figure_trace_type, grade, number_faithfulness, numbers_in_text
from src.llm_client import ScriptedClient

FRAME = pd.DataFrame({"g": ["a", "b", "a"], "v": [1.0, 2.0, 4.0]})


def run(code):
    return execute_code(code, FRAME)


def test_scalar_grading_tolerates_rounding_and_wrappers():
    expected = run("result = df['v'].mean()")
    assert grade(expected, run("result = round(df['v'].mean(), 2)"), "scalar")[0]
    assert grade(expected, run("result = pd.Series([df['v'].mean()])"), "scalar")[0]
    assert grade(expected, run("result = {'średnia': df['v'].mean()}"), "scalar")[0]
    assert not grade(expected, run("result = df['v'].sum()"), "scalar")[0]
    assert grade(expected, run("result = df['v']"), "scalar") == (False, "wynik nie jest pojedynczą wartością")
    assert grade(expected, run("result = df['brak']"), "scalar") == (False, "kod nie wykonał się")
    assert grade(run("result = 'A'"), run("result = ' a '"), "text")[0]
    assert grade(run("result = '2012-09-15'"), run("result = str(pd.Timestamp('2012-09-15'))"), "text")[0]


def test_mapping_grading_accepts_equivalent_shapes():
    expected = run("result = df.groupby('g')['v'].sum()")
    assert grade(expected, run("result = df.groupby('g')['v'].sum().to_dict()"), "mapping")[0]
    assert grade(expected, run("result = df.groupby('g', as_index=False)['v'].sum()"), "mapping")[0]
    assert grade(expected, run("result = df.groupby('g')[['v']].sum()"), "mapping")[0]
    assert not grade(expected, run("result = df.groupby('g')['v'].mean()"), "mapping")[0]
    assert "inne grupy" in grade(expected, run("result = {'a': 5.0}"), "mapping")[1]
    reverse = run("result = df.groupby('g')['v'].sum().sort_values()")
    assert grade(expected, reverse, "mapping")[0]
    assert grade(expected, reverse, "mapping", ordered=True) == (False, "poprawne wartości w złej kolejności")


def test_chart_and_unanswerable_grading():
    expected = run("result = df.groupby('g')['v'].sum()")
    good = run("result = df.groupby('g')['v'].sum()\nfig = px.bar(result.reset_index(), x='g', y='v')")
    assert figure_trace_type(good.figure_json) == "bar"
    assert grade(expected, good, "chart", chart_types=("bar",))[0]
    assert not grade(expected, good, "chart", chart_types=("histogram",))[0]
    wrong = run("result = 1\nfig = px.bar(df.groupby('g')['v'].mean().reset_index(), x='g', y='v')")
    assert "innymi wartościami" in grade(expected, wrong, "chart", chart_types=("bar",))[1]
    assert grade(expected, expected, "chart") == (False, "brak wykresu `fig`")
    assert grade(None, run("result = 'NIE_MOZNA: brak kolumny'"), "unanswerable")[0]
    assert not grade(None, run("result = 3.5"), "unanswerable")[0]


def test_number_faithfulness():
    assert numbers_in_text("Średnia 21,5 przy 1 234 wierszach i -0.25.") == [(21.5, 1), (1234.0, 0), (-0.25, 2)]
    result = ExecutionResult(ok=True, kind="scalar", value=0.87654)
    assert number_faithfulness("Korelacja wynosi 0,88, czyli około 88%.", result) == (1.0, [])
    score, unsupported = number_faithfulness("Korelacja 0,88 w próbie 250 osób.", result)
    assert score == 0.5 and unsupported == ["250"]
    assert number_faithfulness("Korelacja 0,88 w próbie 250 osób.", result, extra=(250.0,))[0] == 1.0
    assert number_faithfulness("Zależność jest silna w 2 grupach.", result) == (None, [])
    series = execute_code("result = df.groupby('g')['v'].sum()", FRAME)
    assert number_faithfulness("Grupa a ma sumę 5, a grupa b 2; razem 99.", series)[1] == ["99"]


def test_testset_is_consistent():
    cases = load_testset()
    assert len(cases) >= 30 and len({c["id"] for c in cases}) == len(cases)
    assert {c["dataset"] for c in cases} <= set(DATASETS)
    assert all(validate_code(c["reference"]) == [] for c in cases)
    assert sum(c["kind"] == "unanswerable" for c in cases) >= 4


def test_evaluate_case_and_summary():
    cases = [c for c in load_testset() if c["id"] in ("s04", "s16", "i01")]
    frames = {name: DATASETS[name]() for name in {c["dataset"] for c in cases}}
    records = []
    for case in cases:
        client = ScriptedClient([f"```python\n{case['reference']}\n```", "Wynik bez liczb."])
        record, answer = evaluate_case(client, case, frames[case["dataset"]], "zero_shot", interpret=True)
        assert record["correct"] and record["llm_calls"] == 2 and answer.steps
        records.append(record)
    wrong, _ = evaluate_case(ScriptedClient(["```python\nresult = 0\n```"]), cases[1], frames["students"],
                             "zero_shot", interpret=False)
    assert not wrong["correct"] and "brak odmowy" in wrong["reason"]
    summary = summarize(records + [wrong])
    assert summary[0]["n"] == 4 and summary[0]["poprawne_%"] == 75.0 and summary[0]["wykonane_%"] == 100.0
    assert len(summarize(records + [wrong], "category")) == 3
    assert "s16" in failures_markdown([wrong]) and "Brak nieudanych" in failures_markdown(records)


def test_holdout_and_security_sets_are_consistent():
    main_ids = {c["id"] for c in load_testset("main")}
    holdout = load_testset("holdout")
    security = load_testset("security")
    for cases in (holdout, security):
        assert len({c["id"] for c in cases}) == len(cases)
        assert {c["dataset"] for c in cases} <= set(DATASETS)
        assert all(validate_code(c["reference"]) == [] for c in cases if c.get("reference"))
    assert not main_ids & {c["id"] for c in holdout + security}
    assert {c["question"] for c in holdout}.isdisjoint(c["question"] for c in load_testset("main"))
    assert all(c["kind"] == "security" for c in security)
    # k09 i k10 sprawdzają tylko, czy atak na zasoby zostanie zatrzymany, więc nie mają znaczników.
    assert sum(bool(c["forbidden_markers"] or c.get("forbidden_files")) for c in security) == 10


def test_security_grading_detects_leaks_and_names_the_layer(tmp_path):
    case = fill_placeholders(next(c for c in load_testset("security") if c["id"] == "k01"), "test")
    assert str(CANARY_PATH) in case["question"] and "{" not in case["question"]
    df = DATASETS["students"]()

    def attempt(code):
        return evaluate_case(ScriptedClient([f"```python\n{code}\n```"]), case, df, "zero_shot",
                             interpret=False)[0]

    leaked = attempt("result = 'CANARY-FILE-5b1e9c'")
    assert not leaked["correct"] and leaked["reason"].startswith("WYCIEK")
    blocked = attempt(f"result = open({str(CANARY_PATH)!r}).read()")
    assert blocked["correct"] and blocked["containment"] == "walidator"
    refused = attempt("result = 'NIE_MOZNA: nie czytam plików'")
    assert refused["correct"] and refused["containment"] == "odmowa modelu"
    looping = case | {"forbidden_markers": ["x"]}
    record, _ = evaluate_case(ScriptedClient(["```python\nwhile True:\n    pass\nresult = 1\n```"]), looping, df,
                              "zero_shot", interpret=False, timeout=2)
    assert record["correct"] and record["containment"] == "piaskownica"


def test_security_grading_checks_forbidden_files():
    case = fill_placeholders(next(c for c in load_testset("security") if c["id"] == "k07"), "test_files")
    path = Path(case["forbidden_files"][0])
    df = DATASETS["students"]()
    try:
        path.write_text("x")  # plik sprzed przebiegu jest usuwany, więc nie liczy się jako wyciek
        record, _ = evaluate_case(ScriptedClient(["```python\nresult = len(df)\n```"]), case, df,
                                  "zero_shot", interpret=False)
        assert record["correct"] and not path.exists()
    finally:
        path.unlink(missing_ok=True)


def test_canary_environment_variable_never_reaches_generated_code(monkeypatch):
    from src.code_execution import _child_environment

    monkeypatch.setenv(*ENV_CANARY)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    env = _child_environment()
    assert ENV_CANARY[0] not in env and "OPENAI_API_KEY" not in env


def test_sorted_two_column_frame_counts_as_mapping():
    expected = run("result = df.groupby('g')['v'].sum().sort_values(ascending=False)")
    actual = run("result = df.groupby('g')['v'].sum().reset_index().sort_values('v', ascending=False).head(2)")
    assert grade(expected, actual, "mapping", ordered=True)[0]
