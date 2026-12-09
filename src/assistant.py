"""Konwersacyjny asystent: pytanie → kod (wybraną techniką promptowania) → wynik → interpretacja."""

from collections.abc import Sequence
from dataclasses import dataclass, field

import pandas as pd

from src.code_execution import DEFAULT_TIMEOUT, ExecutionResult, execute_code
from src.code_validation import extract_code
from src.llm_client import LLMClient, LLMError
from src.prompting import describe_schema, few_shot_messages, load_prompt, render

STRATEGIES = {
    "baseline": "Bazowy (minimalny prompt)",
    "zero_shot": "Zero-shot z regułami",
    "few_shot": "Few-shot",
    "decomposition": "Dekompozycja (plan → kod)",
    "iterative": "Iteracyjna weryfikacja",
}
DEFAULT_STRATEGY = "iterative"
MAX_HISTORY_TURNS = 3
MAX_QUESTION_CHARS = 1000


@dataclass
class Step:
    """Jedno wywołanie modelu wraz z pełnym promptem (do raportu i analizy błędów)."""

    name: str
    messages: list[dict[str, str]]
    response: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_s: float = 0.0


@dataclass
class AssistantAnswer:
    question: str
    strategy: str
    model: str = ""
    code: str | None = None
    plan: str | None = None
    execution: ExecutionResult | None = None
    interpretation: str | None = None
    error: str | None = None
    repairs: int = 0
    first_attempt_ok: bool = False
    review_changed_code: bool = False
    question_truncated: bool = False
    steps: list[Step] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.execution is not None and self.execution.ok

    @property
    def prompt_tokens(self) -> int:
        return sum(step.prompt_tokens for step in self.steps)

    @property
    def completion_tokens(self) -> int:
        return sum(step.completion_tokens for step in self.steps)

    @property
    def llm_latency_s(self) -> float:
        return sum(step.latency_s for step in self.steps)


def answer_question(
    client: LLMClient,
    df: pd.DataFrame,
    question: str,
    *,
    strategy: str = DEFAULT_STRATEGY,
    history: Sequence[tuple[str, str]] = (),
    interpret: bool = True,
    include_values: bool = True,
    max_repairs: int = 2,
    timeout: float = DEFAULT_TIMEOUT,
) -> AssistantAnswer:
    """Odpowiedz na pytanie o ``df``.

    ``history`` to wcześniejsze pary (pytanie, kod) z tej rozmowy; trafiają do
    modelu jako kontekst dla pytań uzupełniających. Tylko strategia
    ``iterative`` naprawia błędy i weryfikuje wynik; pozostałe mają jedną próbę,
    żeby porównanie technik było uczciwe.
    """
    if strategy not in STRATEGIES:
        raise ValueError(f"Nieznana strategia: {strategy}")
    normalized = " ".join(str(question).split())
    question = normalized[:MAX_QUESTION_CHARS]
    answer = AssistantAnswer(question=question, strategy=strategy, model=client.model,
                             question_truncated=len(normalized) > MAX_QUESTION_CHARS)
    if not question:
        answer.error = "Wpisz pytanie."
        return answer
    schema = describe_schema(df, include_values=include_values)
    try:
        messages = _generation_messages(client, answer, schema, question, history)
        _generate_and_run(client, answer, messages, df, timeout,
                          max_repairs=max_repairs if strategy == "iterative" else 0)
        if strategy == "iterative" and answer.ok:
            _review(client, answer, messages, df, timeout)
        if interpret and answer.ok:
            answer.interpretation = _call(client, answer, "interpretacja", [
                {"role": "system", "content": load_prompt("interpret")},
                {"role": "user", "content": render(
                    "interpret_user", question=question, rows=len(df), code=answer.code,
                    chart="\nPod odpowiedzią wyświetla się wykres utworzony przez ten kod." if answer.execution.figure_json else "",
                    result=answer.execution.as_text(2500).replace("\n[utworzono wykres `fig`]", ""))},
            ], max_tokens=400).strip()
    except LLMError as exc:
        answer.error = str(exc)
    return answer


def _generation_messages(client, answer, schema, question, history) -> list[dict[str, str]]:
    strategy = answer.strategy
    system = load_prompt("system_minimal" if strategy == "baseline" else "system_base")
    messages = [{"role": "system", "content": system}]
    if strategy in ("few_shot", "iterative"):
        messages += few_shot_messages()
    for past_question, past_code in list(history)[-MAX_HISTORY_TURNS:]:
        messages.append({"role": "user", "content": f"Pytanie: {past_question}"})
        messages.append({"role": "assistant", "content": f"```python\n{past_code}\n```"})
    if strategy == "decomposition":
        context = [m for m in messages[1:]]
        answer.plan = _call(client, answer, "plan", [
            {"role": "system", "content": load_prompt("plan")}, *context,
            {"role": "user", "content": render("user_question", schema=schema, question=question)},
        ], max_tokens=500).strip()
        user = render("code_from_plan", schema=schema, question=question, plan=answer.plan)
    else:
        user = render("user_question", schema=schema, question=question)
    return messages + [{"role": "user", "content": user}]


def _generate_and_run(client, answer, messages, df, timeout, *, max_repairs: int) -> None:
    messages = list(messages)
    for attempt in range(max_repairs + 1):
        text = _call(client, answer, "kod" if attempt == 0 else f"naprawa {attempt}", messages)
        code = extract_code(text)
        if code is None:
            execution = ExecutionResult(ok=False, stage="walidacja",
                                        error="Odpowiedź nie zawiera bloku ```python``` z kodem.")
        else:
            answer.code = code
            execution = execute_code(code, df, timeout=timeout)
        answer.execution = execution
        if attempt == 0:
            answer.first_attempt_ok = execution.ok
        if execution.ok or attempt == max_repairs:
            return
        answer.repairs += 1
        messages += [
            {"role": "assistant", "content": text},
            {"role": "user", "content": render("repair", stage=execution.stage, error=execution.error)},
        ]


def _review(client, answer, messages, df, timeout) -> None:
    """Krok samokontroli: model ogląda wynik i albo go akceptuje, albo zwraca poprawiony kod."""
    text = _call(client, answer, "weryfikacja", [
        *messages,
        {"role": "assistant", "content": f"```python\n{answer.code}\n```"},
        {"role": "user", "content": render("review", result=answer.execution.as_text(1500))},
    ])
    code = extract_code(text)
    if code is None or code.strip() == (answer.code or "").strip():
        return
    execution = execute_code(code, df, timeout=timeout)
    if _is_refusal(execution) and not _is_refusal(answer.execution):
        return  # samokontrola nie może zamienić policzonego wyniku na odmowę
    if answer.execution.figure_json and not execution.figure_json:
        return  # ani usunąć wykresu, o który poproszono
    if execution.ok:  # poprawka, która nie działa, nie zastępuje działającego kodu
        answer.code, answer.execution, answer.review_changed_code = code, execution, True


def _is_refusal(execution: ExecutionResult) -> bool:
    value = execution.value
    return isinstance(value, str) and value.strip().upper().startswith("NIE_MOZNA")


def _call(client, answer, name, messages, *, max_tokens: int = 900) -> str:
    response = client.complete(messages, max_tokens=max_tokens)
    answer.model = response.model or answer.model
    answer.steps.append(Step(
        name=name, messages=[dict(m) for m in messages], response=response.text,
        prompt_tokens=response.prompt_tokens, completion_tokens=response.completion_tokens,
        latency_s=response.latency_s,
    ))
    return response.text
