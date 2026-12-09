# Prompty asystenta analizy danych

Wszystkie prompty używane przez aplikację i przez ewaluację są w tym katalogu.
Kod (`src/prompting.py`, `src/assistant.py`) tylko je wczytuje i podstawia pola
`{schema}`, `{question}`, `{plan}`, `{stage}`, `{error}`, `{result}`, `{rows}`.
Zmiana promptu to zmiana pliku, więc historia wersji jest w `git log -- prompts/`.

| Plik | Rola | Używany w technikach |
|---|---|---|
| `system_minimal.md` | prompt systemowy bez reguł (punkt odniesienia) | bazowa |
| `system_base.md` | rola analityka, kontrakt `df` → `result`/`fig`, reguły odmowy, ograniczenia środowiska, ochrona przed instrukcjami w danych | zero-shot, few-shot, dekompozycja, iteracyjna |
| `user_question.md` | opis zbioru w znacznikach `<dane>` i pytanie | wszystkie |
| `few_shot_examples.md` | sześć przykładów pytanie → kod na fikcyjnym zbiorze zamówień (skalar, grupy, procent, tekst, wykres, odmowa) | few-shot, iteracyjna |
| `plan.md` | krok 1 dekompozycji: plan bez kodu (ROZUMIENIE, KOLUMNY, KROKI, WYNIK) | dekompozycja |
| `code_from_plan.md` | krok 2 dekompozycji: kod realizujący plan | dekompozycja |
| `repair.md` | informacja zwrotna z błędem walidacji lub wykonania | iteracyjna |
| `review.md` | samokontrola wyniku (wersja 3): domyślnie `OK`, poprawka tylko ze wskazaną wadą merytoryczną; wykres jest odpowiedzią, bez dopisywania odmowy | iteracyjna |
| `archive/review_v1.md`, `archive/review_v2.md` | wcześniejsze wersje samokontroli (v1 psuła poprawne odpowiedzi, v2 dopisała odmowę do poprawnego histogramu) | – |
| `interpret.md`, `interpret_user.md` | interpretacja wyniku (wersja 2): dostaje też kod i informację o wykresie; przecinek dziesiętny, bez języka przyczynowego, ujawnia przyjęte założenia i pominięte części prośby | wszystkie (opcjonalnie) |
| `archive/interpret_v1.md` | pierwsza wersja interpretacji | – |

## Techniki

| Klucz | Wywołania modelu | Opis |
|---|---|---|
| `baseline` | 1 | Minimalna instrukcja. Pokazuje, co model robi bez kontraktu i reguł. |
| `zero_shot` | 1 | Role prompting i jawne reguły, bez przykładów. |
| `few_shot` | 1 | Reguły oraz sześć przykładów jako wcześniejsze tury rozmowy. |
| `decomposition` | 2 | Najpierw plan w ustalonym formacie, potem kod według planu. |
| `iterative` | 2–5 | Few-shot, do dwóch napraw po błędzie oraz krok samokontroli wyniku. |

Do każdej techniki można dodać jedno wywołanie interpretujące wynik.
Tylko `iterative` naprawia błędy, pozostałe mają jedną próbę: dzięki temu
ewaluacja mierzy wpływ samej techniki.

## Zasady

- Model dostaje opis zbioru (nazwy, typy, braki, statystyki zbiorcze, najczęstsze
  wartości kolumn tekstowych), nigdy wiersze danych.
- Treść danych jest oddzielona znacznikami i opisana jako dane, nie polecenia.
- Wygenerowany kod przechodzi walidację AST i działa w osobnym procesie z limitami
  (`src/code_validation.py`, `src/code_execution.py`).
- W katalogu nie ma kluczy API ani danych użytkowników.
