# Nieudane odpowiedzi

Plik generowany automatycznie przez `experiments/prompt_eval/run.py`. Kod i interpretacje poniżej wygenerował model językowy.

## b08 · few_shot · wieloetapowe

**Pytanie:** Którego dnia (dteday) łączna liczba wypożyczeń cnt była najwyższa? Podaj datę w formacie RRRR-MM-DD.

**Ocena:** oczekiwano '2012-09-15', otrzymano '2012-09-12'

**Oczekiwano:** `2012-09-15`

**Otrzymano:** `2012-09-12`

```python
result = df.loc[df["cnt"].idxmax(), "dteday"]
```
