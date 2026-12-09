from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from src.llm_client import LLMError, ScriptedClient

APP_PATH = Path(__file__).parents[1] / "app.py"


def widget(collection, key):
    return next(item for item in collection if item.key == key)


def open_sample(monkeypatch, key="sk-test"):
    if key:
        monkeypatch.setenv("OPENAI_API_KEY", key)
    else:
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
    app.button[0].click().run()
    assert not app.exception
    return app


def test_question_requires_key_and_consent(monkeypatch):
    app = open_sample(monkeypatch, key=None)
    assert any(tab.label == "Asystent AI" for tab in app.tabs)
    assert app.chat_input[0].disabled
    assert any("podaj klucz API" in info.value for info in app.info)
    widget(app.text_input, "assistant_api_key").set_value("sk-test").run()
    assert app.chat_input[0].disabled
    assert any(info.value == "Aby zadać pytanie, zaznacz zgodę w ustawieniach asystenta." for info in app.info)
    widget(app.checkbox, "assistant_consent").check().run()
    assert not app.chat_input[0].disabled
    app.chat_input[0].set_value("   ").run()
    assert not app.exception and not app.chat_message


def test_question_answer_and_follow_up(monkeypatch):
    app = open_sample(monkeypatch)
    widget(app.checkbox, "assistant_consent").check().run()
    client = ScriptedClient([
        "```python\nresult = df.groupby('kierunek')['wynik_egzaminu'].mean()\nfig = px.bar(result.reset_index(), x='kierunek', y='wynik_egzaminu')\n```",
        "OK", "Najwyższą średnią ma Informatyka.",
        "```python\nresult = df['wiek'].mean()\n```", "OK", "Średni wiek to 21.",
    ])
    with patch("src.assistant_ui.build_client", return_value=client):
        app.chat_input[0].set_value("Średni wynik według kierunku na wykresie").run()
        assert not app.exception
        texts = [m.value for m in app.markdown]
        assert "Najwyższą średnią ma Informatyka." in texts
        assert len(app.get("plotly_chart")) == 2  # zakładka Wizualizacje + odpowiedź asystenta
        assert any("result = df.groupby" in code.value for code in app.code)
        app.chat_input[0].set_value("A średni wiek?").run()
        assert not app.exception
        assert "**Wynik:** 21" in [m.value for m in app.markdown]
        long_question = "Jaki jest średni wiek? " * 60
        client.responses.extend(["```python\nresult = df['wiek'].mean()\n```", "OK", "Średni wiek to 21."])
        app.chat_input[0].set_value(long_question).run()
        assert any("Pytanie skrócono do 1000 znaków." in c.value for c in app.caption)
    follow_up = client.calls[3]
    assert any(m["role"] == "assistant" and "groupby('kierunek')" in m["content"] for m in follow_up)
    assert len(app.chat_message) == 6
    widget(app.button, "assistant_clear").click().run()
    assert not app.chat_message


def test_api_error_is_shown(monkeypatch):
    app = open_sample(monkeypatch)
    widget(app.checkbox, "assistant_consent").check().run()
    with patch("src.assistant_ui.build_client", side_effect=LLMError("Błąd API OpenAI: limit")):
        app.chat_input[0].set_value("Pytanie").run()
    assert not app.exception and any("limit" in error.value for error in app.error)
