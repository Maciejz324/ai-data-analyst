import pandas as pd
import pytest

from experiments.prompt_eval.run import DATASETS, evaluate_case, failures_markdown, load_testset, summarize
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
