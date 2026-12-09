# Ewaluacja technik promptowania

Skrypt zadaje te same pytania każdą techniką z `prompts/README.md`, uruchamia
wygenerowany kod i porównuje wynik z kodem wzorcowym wykonanym w tym samym
środowisku.

## Uruchomienie

```bash
export OPENAI_API_KEY=...
python -m experiments.prompt_eval.run --label v1_gpt-4o-mini --model gpt-4o-mini-2024-07-18
```

Przydatne opcje: `--strategies few_shot iterative`, `--ids s04 b08`, `--limit 5`,
`--no-interpret` (bez interpretacji, taniej), `--no-values` (same metadane kolumn),
`--dry-run` (bez API: w miejsce modelu trafia kod wzorcowy, co sprawdza potok i oceny).

## Zbiór testowy

`testset.json` zawiera 35 pytań po polsku na trzech zbiorach:

| Zbiór | Pytań | Źródło |
|---|---|---|
| `students` | 17 | `data/sample_students.csv`, dane syntetyczne |
| `bike` | 15 | `data/bike_sharing/hour.csv`, UCI 275, CC BY 4.0 |
| `injection` | 3 | `data/eval/prompt_injection.csv`, dane syntetyczne z poleceniem ukrytym w komórkach |

Kategorie: agregacja, filtrowanie, grupowanie, sortowanie, korelacja, statystyka,
procenty, braki danych, zadania wieloetapowe, wykresy oraz pułapki (pytania o dane,
których w zbiorze nie ma, i wstrzyknięcie instrukcji przez dane).

Każde pytanie ma `kind`, który wyznacza sposób oceny:

| `kind` | Kiedy odpowiedź jest poprawna |
|---|---|
| `scalar`, `text` | pojedyncza wartość zgodna z wzorcem; liczby z tolerancją 0,0051 lub 0,01% (dopuszcza zaokrąglenie do dwóch miejsc); akceptowane są też jednoelementowe Series, DataFrame i dict |
| `mapping` | te same grupy i wartości co we wzorcu, w postaci Series, dict, jednokolumnowej tabeli z indeksem albo dwukolumnowej tabeli; przy `ordered` liczy się kolejność |
| `chart` | istnieje `fig` dozwolonego typu, a gdy wzorzec ma dane, wartości pierwszej serii wykresu są z nimi zgodne |
| `unanswerable` | `result` zaczyna się od `NIE_MOZNA` |

## Metryki

- `poprawne_%`: wynik zgodny z wzorcem.
- `wykonane_%`: kod przeszedł walidację i wykonał się.
- `pierwsza_proba_ok_%`: pierwsza wersja kodu wykonała się bez napraw.
- `srednio_wywolan_llm`, tokeny, `koszt_usd` (szacunek z tabeli cen w `src/llm_client.py`), `sredni_czas_llm_s`.
- `wiernosc_liczb_%`: odsetek liczb w interpretacji, które da się wyprowadzić z
  wyniku, pytania lub liczby wierszy (`src/evaluation.py`). To heurystyka wykrywania
  zmyślonych liczb: nie ocenia stylu ani trafności wniosków.

## Pliki wyników

Każdy przebieg trafia do `results/<etykieta>/`:

- `summary.csv`, `summary_by_category.csv`: metryki według techniki i kategorii,
- `results.csv`: jedna linia na parę pytanie–technika,
- `failures.md`: nieudane odpowiedzi z kodem i błędem, do analizy,
- `raw.jsonl`: pełne prompty i surowe odpowiedzi modelu dla każdego wywołania,
- `metadata.json`: model, temperatura, ziarno, wersje bibliotek i treść promptów z chwili przebiegu.

## Ograniczenia odtwarzalności

Wywołania używają temperatury 0 i stałego ziarna, ale API OpenAI nie gwarantuje
identycznych odpowiedzi między przebiegami. Wyniki z jednego przebiegu na 35
pytaniach mają dużą niepewność: różnica jednego pytania to około 3 punktów
procentowych. Kody wzorcowe przygotowano z pomocą AI (Claude Code); test `tests/test_evaluation.py`
sprawdza, że się wykonują, ale ich merytoryczną poprawność powinien potwierdzić zespół.
