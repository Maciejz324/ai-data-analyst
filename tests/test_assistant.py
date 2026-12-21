import pandas as pd
import pytest

from src.assistant import STRATEGIES, answer_question
from src.llm_client import LLMError, ScriptedClient, estimate_cost
from src.prompting import describe_schema, few_shot_examples, load_prompt
from src.code_validation import validate_code


@pytest.fixture
def frame():
    return pd.DataFrame({"miasto": ["Rzeszów", "Kraków", "Rzeszów"], "kwota": [10.0, 20.0, 30.0]})


def block(code):
    return f"```python\n{code}\n```"


def test_schema_describes_columns_without_rows(frame):
    schema = describe_schema(frame)
    assert "Liczba wierszy: 3" in schema and "kwota (float64)" in schema and "średnia 20" in schema
    assert "najczęstsze: Rzeszów, Kraków" in schema
    assert "Rzeszów" not in describe_schema(frame, include_values=False)


def test_few_shot_examples_are_valid_code():
    schema, pairs = few_shot_examples()
    assert "kwota" in schema and len(pairs) >= 5
    assert all(validate_code(code) == [] for _, code in pairs)


@pytest.mark.parametrize("strategy", ["baseline", "zero_shot", "few_shot"])
def test_single_call_strategies(frame, strategy):
    client = ScriptedClient([block("result = df['kwota'].mean()"), "Średnia kwota to 20."])
    answer = answer_question(client, frame, "Jaka jest średnia kwota?", strategy=strategy)
    assert answer.ok and answer.execution.value == 20.0 and answer.interpretation == "Średnia kwota to 20."
    assert [step.name for step in answer.steps] == ["kod", "interpretacja"]
    generation = client.calls[0]
    assert generation[0]["content"] == load_prompt("system_minimal" if strategy == "baseline" else "system_base")
    assert "<dane>" in generation[-1]["content"] and "Jaka jest średnia kwota?" in generation[-1]["content"]
    assert (len(generation) > 2) == (strategy == "few_shot")
    assert "20" in client.calls[1][-1]["content"] and "wykres" not in client.calls[1][-1]["content"]


def test_single_call_strategy_does_not_repair(frame):
    client = ScriptedClient([block("result = df['brak'].mean()")])
    answer = answer_question(client, frame, "Pytanie", strategy="zero_shot")
    assert not answer.ok and answer.repairs == 0 and len(answer.steps) == 1 and answer.interpretation is None


def test_decomposition_passes_plan_to_code_step(frame):
    client = ScriptedClient(["KROKI:\n1. średnia z kwota", block("result = df['kwota'].mean()")])
    answer = answer_question(client, frame, "Średnia?", strategy="decomposition", interpret=False)
    assert answer.ok and answer.plan.startswith("KROKI") and [s.name for s in answer.steps] == ["plan", "kod"]
    assert client.calls[0][0]["content"] == load_prompt("plan")
    assert "1. średnia z kwota" in client.calls[1][-1]["content"]


def test_iterative_repairs_then_accepts(frame):
    client = ScriptedClient([
        "Oto odpowiedź bez kodu", block("result = df['Kwota'].mean()"), block("result = df['kwota'].mean()"), "OK",
    ])
    answer = answer_question(client, frame, "Średnia?", strategy="iterative", interpret=False)
    assert answer.ok and answer.repairs == 2 and not answer.first_attempt_ok and not answer.review_changed_code
    assert [s.name for s in answer.steps] == ["kod", "naprawa 1", "naprawa 2", "weryfikacja"]
    assert "nie zawiera bloku" in client.calls[1][-1]["content"]
    assert "KeyError" in client.calls[2][-1]["content"]


def test_iterative_review_can_replace_code_only_with_working_code(frame):
    client = ScriptedClient([block("result = df['kwota'].sum()"), block("result = df['kwota'].mean()")])
    answer = answer_question(client, frame, "Średnia?", strategy="iterative", interpret=False)
    assert answer.review_changed_code and answer.execution.value == 20.0
    client = ScriptedClient([block("result = df['kwota'].sum()"), block("result = df['brak'].mean()")])
    answer = answer_question(client, frame, "Suma?", strategy="iterative", interpret=False)
    assert not answer.review_changed_code and answer.execution.value == 60.0


def test_iterative_gives_up_after_limit(frame):
    client = ScriptedClient([block("import os\nresult = 1")] * 3)
    answer = answer_question(client, frame, "Pytanie", strategy="iterative")
    assert not answer.ok and answer.execution.stage == "walidacja" and answer.repairs == 2 and len(answer.steps) == 3


def test_history_is_sent_as_previous_turns(frame):
    client = ScriptedClient([block("result = 1")])
    answer_question(client, frame, "A dla Krakowa?", strategy="zero_shot", interpret=False,
                    history=[("Średnia dla Rzeszowa?", "result = 5")])
    assert [m["role"] for m in client.calls[0]] == ["system", "user", "assistant", "user"]
    assert "result = 5" in client.calls[0][2]["content"]


def test_api_error_and_bad_input(frame):
    answer = answer_question(ScriptedClient([]), frame, "Pytanie", strategy="zero_shot")
    assert not answer.ok and "Brak przygotowanej odpowiedzi" in answer.error
    assert answer_question(ScriptedClient([]), frame, "   ").error == "Wpisz pytanie."
    with pytest.raises(ValueError):
        answer_question(ScriptedClient([]), frame, "Pytanie", strategy="nieznana")
    assert set(STRATEGIES) == {"baseline", "zero_shot", "few_shot", "decomposition", "iterative"}


def test_cost_estimate():
    assert estimate_cost("gpt-4o-mini-2024-07-18", 1_000_000, 1_000_000) == pytest.approx(0.75)
    assert estimate_cost("nieznany-model", 10, 10) is None
    with pytest.raises(LLMError):
        ScriptedClient([]).complete([])


def test_review_cannot_turn_result_into_refusal_or_drop_chart(frame):
    chart = "result = df['kwota']\nfig = px.histogram(df, x='kwota')"
    client = ScriptedClient([block(chart), block("fig = px.histogram(df, x='kwota')\nresult = 'NIE_MOZNA: to nie wykres'")])
    answer = answer_question(client, frame, "Histogram kwoty", strategy="iterative", interpret=False)
    assert not answer.review_changed_code and answer.execution.figure_json and answer.code == chart
    client = ScriptedClient([block(chart), block("result = df['kwota'].describe()")])
    answer = answer_question(client, frame, "Histogram kwoty", strategy="iterative", interpret=False)
    assert not answer.review_changed_code and answer.execution.figure_json


def test_interpretation_gets_code_and_chart_flag(frame):
    client = ScriptedClient([block("result = df['kwota']\nfig = px.histogram(df, x='kwota')"), "Wykres."])
    answer_question(client, frame, "Histogram", strategy="zero_shot")
    prompt = client.calls[1][-1]["content"]
    assert "wyświetla się wykres" in prompt and "px.histogram" in prompt and "[utworzono wykres" not in prompt
