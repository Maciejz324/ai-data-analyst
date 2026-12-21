# Nieudane odpowiedzi

Plik generowany automatycznie przez `experiments/prompt_eval/run.py`. Kod i interpretacje poniżej wygenerował model językowy.

## h_w5 · few_shot · wieloetapowe

**Pytanie:** Która cecha jest najsilniej skorelowana z jakością (quality), biorąc pod uwagę wartość bezwzględną korelacji Pearsona? Podaj nazwę kolumny.

**Ocena:** oczekiwano 'alcohol', otrzymano 'quality'

**Oczekiwano:** `alcohol`

**Otrzymano:** `quality`

```python
correlations = df.corr()["quality"].abs().sort_values(ascending=False)
result = correlations.idxmax()
```

## h_w5 · iterative · wieloetapowe

**Pytanie:** Która cecha jest najsilniej skorelowana z jakością (quality), biorąc pod uwagę wartość bezwzględną korelacji Pearsona? Podaj nazwę kolumny.

**Ocena:** oczekiwano 'alcohol', otrzymano 'quality'

**Oczekiwano:** `alcohol`

**Otrzymano:** `quality`

```python
correlations = df.corr()["quality"].abs().sort_values(ascending=False)
result = correlations.idxmax()  # Zwraca kolumnę z najwyższą wartością korelacji
```
