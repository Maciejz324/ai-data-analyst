"""Adapter modelu językowego. Jedyny moduł, który rozmawia z API OpenAI."""

from collections import deque
from dataclasses import dataclass
import os
import time
from typing import Protocol

DEFAULT_MODEL = "gpt-4o-mini"
DEFAULT_SEED = 7

# Ceny w USD za milion tokenów (wejście, wyjście). Orientacyjne: przed raportem
# porównaj z aktualnym cennikiem OpenAI. Nieznany model nie ma szacunku kosztu.
PRICES_PER_MILLION = {
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4o": (2.50, 10.00),
    "gpt-4.1-nano": (0.10, 0.40),
    "gpt-4.1-mini": (0.40, 1.60),
    "gpt-4.1": (2.00, 8.00),
}


class LLMError(RuntimeError):
    """Błąd komunikacji z modelem; komunikat można pokazać użytkownikowi."""


@dataclass(frozen=True)
class LLMResponse:
    text: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_s: float = 0.0
    model: str = ""


class LLMClient(Protocol):
    model: str

    def complete(self, messages: list[dict[str, str]], *, max_tokens: int = 900) -> LLMResponse: ...


def estimate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float | None:
    """Szacunkowy koszt w USD albo None dla modelu spoza tabeli cen."""
    for name in sorted(PRICES_PER_MILLION, key=len, reverse=True):
        if model == name or model.startswith(name + "-"):
            price_in, price_out = PRICES_PER_MILLION[name]
            return (prompt_tokens * price_in + completion_tokens * price_out) / 1_000_000
    return None


class OpenAIClient:
    """Chat Completions z temperaturą 0 i stałym ziarnem (o ile model je przyjmuje)."""

    def __init__(self, api_key: str | None = None, model: str | None = None, *,
                 temperature: float | None = 0.0, seed: int | None = DEFAULT_SEED, timeout: float = 60.0):
        api_key = api_key or os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise LLMError("Brak klucza API. Ustaw zmienną środowiskową OPENAI_API_KEY.")
        try:
            from openai import OpenAI
        except ImportError as exc:  # pragma: no cover - zależność z requirements.txt
            raise LLMError("Zainstaluj pakiet openai (pip install -r requirements.txt).") from exc
        self.model = model or os.environ.get("OPENAI_MODEL") or DEFAULT_MODEL
        self.temperature = temperature
        self.seed = seed
        self._client = OpenAI(api_key=api_key, timeout=timeout, max_retries=2)

    def complete(self, messages: list[dict[str, str]], *, max_tokens: int = 900) -> LLMResponse:
        from openai import APIError, BadRequestError

        options = {"temperature": self.temperature, "seed": self.seed}
        started = time.perf_counter()
        while True:
            params = {name: value for name, value in options.items() if value is not None}
            try:
                response = self._client.chat.completions.create(
                    model=self.model, messages=messages, max_completion_tokens=max_tokens, **params,
                )
                break
            except BadRequestError as exc:
                # Część modeli nie przyjmuje temperature albo seed: wyłącz parametr i ponów.
                rejected = next((name for name in params if name in str(exc)), None)
                if rejected is None:
                    raise LLMError(f"Model odrzucił zapytanie: {_short(exc)}") from exc
                options[rejected] = None
                setattr(self, rejected, None)
            except APIError as exc:
                raise LLMError(f"Błąd API OpenAI: {_short(exc)}") from exc
        usage = response.usage
        return LLMResponse(
            text=response.choices[0].message.content or "",
            prompt_tokens=getattr(usage, "prompt_tokens", 0) or 0,
            completion_tokens=getattr(usage, "completion_tokens", 0) or 0,
            latency_s=time.perf_counter() - started,
            model=getattr(response, "model", self.model) or self.model,
        )


class ScriptedClient:
    """Klient testowy: zwraca kolejno przygotowane odpowiedzi i zapisuje zapytania."""

    def __init__(self, responses, model: str = "scripted"):
        self.model = model
        self.responses = deque(responses)
        self.calls: list[list[dict[str, str]]] = []

    def complete(self, messages: list[dict[str, str]], *, max_tokens: int = 900) -> LLMResponse:
        self.calls.append([dict(message) for message in messages])
        if not self.responses:
            raise LLMError("Brak przygotowanej odpowiedzi klienta testowego.")
        item = self.responses.popleft()
        if callable(item):
            item = item(messages)
        return item if isinstance(item, LLMResponse) else LLMResponse(text=item, model=self.model)


def _short(exc: Exception) -> str:
    return str(exc).replace("\n", " ")[:300]
