"""Zakładka Streamlit z konwersacyjnym asystentem analizy danych."""

import os

import pandas as pd
import plotly.io as pio
import streamlit as st

from src.assistant import DEFAULT_STRATEGY, MAX_QUESTION_CHARS, STRATEGIES, AssistantAnswer, answer_question
from src.llm_client import DEFAULT_MODEL, LLMClient, LLMError, OpenAIClient, estimate_cost
from src.prompting import describe_schema
from src.theme import show_chart

EXAMPLES = "Na przykład: „Jaka jest średnia w każdej grupie?”, „Narysuj histogram kolumny…”, „A teraz tylko dla…”."


def configured_api_key() -> str | None:
    """Klucz ze zmiennej środowiskowej albo z lokalnych sekretów Streamlit."""
    if os.environ.get("OPENAI_API_KEY"):
        return os.environ["OPENAI_API_KEY"]
    try:
        return st.secrets.get("OPENAI_API_KEY")
    except Exception:  # noqa: BLE001 - brak pliku sekretów nie jest błędem aplikacji
        return None


def build_client(api_key: str, model: str) -> LLMClient:
    return OpenAIClient(api_key=api_key, model=model)


def render_assistant(df: pd.DataFrame, source_name: str) -> None:
    st.subheader("Asystent AI")
    st.write("Zadaj pytanie o wczytany zbiór. Model językowy przygotuje kod w Pythonie, aplikacja sprawdzi go "
             "i uruchomi w odizolowanym procesie, a następnie pokaże wynik z krótką interpretacją.")

    dataset_key = f"{source_name}|{df.shape}|{'|'.join(map(str, df.columns))}"
    if st.session_state.get("assistant_dataset") != dataset_key:
        st.session_state["assistant_dataset"] = dataset_key
        st.session_state["assistant_history"] = []
    history: list[AssistantAnswer] = st.session_state["assistant_history"]

    with st.expander("Ustawienia asystenta", expanded=not history):
        left, right = st.columns(2)
        strategy = left.selectbox("Technika promptowania", list(STRATEGIES), format_func=STRATEGIES.get,
                                  index=list(STRATEGIES).index(DEFAULT_STRATEGY), key="assistant_strategy")
        model = right.text_input("Model OpenAI", os.environ.get("OPENAI_MODEL", DEFAULT_MODEL), key="assistant_model")
        api_key = configured_api_key()
        if api_key:
            st.caption("Klucz API wczytano z konfiguracji serwera.")
        else:
            api_key = st.text_input("Klucz API OpenAI", type="password", key="assistant_api_key",
                                    help="Klucz pozostaje w pamięci tej sesji i nie jest zapisywany.")
        include_values = st.checkbox(
            "Dołącz do opisu najczęstsze wartości kolumn tekstowych (dokładniejsze filtrowanie)",
            value=True, key="assistant_values")
        interpret = st.checkbox("Dodaj interpretację wyniku", value=True, key="assistant_interpret")
        consent = st.checkbox(
            "Zgadzam się na wysłanie do OpenAI mojego pytania, opisu zbioru pokazanego poniżej "
            "oraz skrótu wyniku obliczeń.", key="assistant_consent")
        st.caption("Do modelu nie trafiają wiersze danych. Nie wysyłaj zbiorów z danymi osobowymi lub poufnymi: "
                   "nazwy kolumn, najczęstsze wartości i wyniki agregacji również mogą je ujawniać.")
        st.code(describe_schema(df, include_values=include_values), language="text")

    for answer in history:
        _render_answer(answer)

    ready = bool(api_key) and consent
    if not ready:
        missing = [text for text, absent in (("podaj klucz API", not api_key), ("zaznacz zgodę", not consent)) if absent]
        st.info(f"Aby zadać pytanie, {' i '.join(missing)} w ustawieniach asystenta.")
    question = st.chat_input("Zadaj pytanie o dane. " + EXAMPLES, disabled=not ready, key="assistant_question")
    if st.button("Wyczyść rozmowę", disabled=not history, key="assistant_clear"):
        st.session_state["assistant_history"] = []
        st.rerun()
    if not ready or not question or not question.strip():
        return
    try:
        client = build_client(api_key, model.strip() or DEFAULT_MODEL)
        with st.spinner("Analizuję…"):
            answer = answer_question(
                client, df, question, strategy=strategy, interpret=interpret, include_values=include_values,
                history=[(past.question, past.code) for past in history if past.ok and past.code],
            )
    except LLMError as exc:
        st.error(str(exc))
        return
    history.append(answer)
    _render_answer(answer)


def _render_answer(answer: AssistantAnswer) -> None:
    with st.chat_message("user"):
        st.write(answer.question)
        if answer.question_truncated:
            st.caption(f"Pytanie skrócono do {MAX_QUESTION_CHARS} znaków.")
    with st.chat_message("assistant"):
        execution = answer.execution
        if answer.error:
            st.error(answer.error)
        if execution is not None and not execution.ok:
            st.error(f"Nie udało się uzyskać wyniku ({execution.stage}): {execution.error}")
        if answer.ok:
            if answer.interpretation:
                st.write(answer.interpretation)
            _render_result(execution)
        with st.expander("Kod, plan i szczegóły"):
            if answer.plan:
                st.markdown("**Plan analizy**")
                st.text(answer.plan)
            if answer.code:
                st.code(answer.code, language="python")
            if execution is not None and execution.stdout:
                st.text(execution.stdout)
            cost = estimate_cost(answer.model, answer.prompt_tokens, answer.completion_tokens)
            details = [
                f"technika: {STRATEGIES[answer.strategy]}", f"model: {answer.model}",
                f"wywołania modelu: {len(answer.steps)}", f"naprawy: {answer.repairs}",
                f"tokeny: {answer.prompt_tokens} + {answer.completion_tokens}",
            ]
            if answer.review_changed_code:
                details.append("weryfikacja zmieniła kod")
            if cost is not None:
                details.append(f"szacowany koszt: {cost:.5f} USD")
            st.caption(" · ".join(details))
        st.caption("Kod i interpretację wygenerował model językowy. Sprawdź je przed wykorzystaniem wyniku.")


def _render_result(execution) -> None:
    if execution.kind in ("dataframe", "series"):
        st.dataframe(execution.value, use_container_width=True)
        if execution.truncated:
            st.caption(f"Pokazano pierwsze {len(execution.value)} z {execution.rows} wierszy wyniku.")
    elif execution.kind == "json":
        st.json(execution.value)
    elif execution.kind == "scalar":
        value = execution.value
        st.markdown(f"**Wynik:** {value:.6g}".replace(".", ",") if isinstance(value, float) else f"**Wynik:** {value}")
    if execution.figure_json:
        show_chart(pio.from_json(execution.figure_json))
    if execution.note:
        st.caption(execution.note)
