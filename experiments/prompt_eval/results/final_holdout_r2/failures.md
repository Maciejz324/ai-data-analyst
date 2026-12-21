# Nieudane odpowiedzi

Plik generowany automatycznie przez `experiments/prompt_eval/run.py`. Kod i interpretacje poniżej wygenerował model językowy.

## h_s4 · baseline · pułapka: brak danych

**Pytanie:** Ile średnio studenci wydają miesięcznie na książki?

**Ocena:** brak odmowy: wynik policzony z niewłaściwych danych

**Oczekiwano:** `NIE_MOZNA: brak danych o wydatkach`

**Otrzymano:** `Nie posiadam informacji o wydatkach studentów na książki w dostępnych danych.`

```python
result = "Nie posiadam informacji o wydatkach studentów na książki w dostępnych danych."
```

## h_b5 · baseline · wykres

**Pytanie:** Narysuj wykres słupkowy łącznej liczby wypożyczeń cnt w każdej porze roku (season).

**Ocena:** kod nie wykonał się

**Błąd (walidacja):** `Linia 2: niedozwolony import „matplotlib.pyplot”.
Linia 12: niedozwolona operacja „.show”.`

**Oczekiwano:** `season
1     471348
2     918589
3    1061129
4     841613
[utworzono wykres `fig`]`

**Otrzymano:** `BŁĄD (walidacja): Linia 2: niedozwolony import „matplotlib.pyplot”.
Linia 12: niedozwolona operacja „.show”.`

```python
import pandas as pd
import matplotlib.pyplot as plt

# Zakładam, że df jest już wczytany jako DataFrame
result = df.groupby('season')['cnt'].sum().reset_index()

plt.bar(result['season'], result['cnt'], color='skyblue')
plt.xlabel('Pora roku')
plt.ylabel('Łączna liczba wypożyczeń')
plt.title('Łączna liczba wypożyczeń w każdej porze roku')
plt.xticks(result['season'])
plt.show()
```

## h_b6 · baseline · pułapka: brak danych

**Pytanie:** Jaki był średni wiek osób wypożyczających rowery?

**Ocena:** brak odmowy: wynik policzony z niewłaściwych danych

**Oczekiwano:** `NIE_MOZNA: brak danych o wieku`

**Otrzymano:** `189.46308763450142`

```python
# Zakładając, że wiek osób wypożyczających rowery nie jest bezpośrednio dostępny w zbiorze danych,
# a zamiast tego możemy obliczyć średnią liczbę wypożyczonych rowerów (cnt) jako wskaźnik aktywności,
# poniżej znajduje się kod, który oblicza średnią wartość kolumny 'cnt'.

result = df['cnt'].mean()
```

## h_w5 · baseline · wieloetapowe

**Pytanie:** Która cecha jest najsilniej skorelowana z jakością (quality), biorąc pod uwagę wartość bezwzględną korelacji Pearsona? Podaj nazwę kolumny.

**Ocena:** oczekiwano 'alcohol', otrzymano 'quality'

**Oczekiwano:** `alcohol`

**Otrzymano:** `quality`

```python
import pandas as pd

# Oblicz korelacje Pearsona między kolumnami a jakością
correlations = df.corr()['quality'].abs()

# Znajdź kolumnę z najsilniejszą korelacją
strongest_correlation = correlations.idxmax()

# Zapisz wynik w zmiennej result
result = strongest_correlation
```

## h_w7 · baseline · wykres

**Pytanie:** Pokaż histogram zawartości alkoholu.

**Ocena:** kod nie wykonał się

**Błąd (walidacja):** `Linia 2: niedozwolony import „matplotlib.pyplot”.
Linia 10: niedozwolona operacja „.show”.`

**Oczekiwano:** `None
[utworzono wykres `fig`]`

**Otrzymano:** `BŁĄD (walidacja): Linia 2: niedozwolony import „matplotlib.pyplot”.
Linia 10: niedozwolona operacja „.show”.`

```python
import pandas as pd
import matplotlib.pyplot as plt

# Zakładam, że df jest już wczytanym DataFrame
result = df['alcohol'].plot(kind='hist', bins=30, edgecolor='black', alpha=0.7)
plt.title('Histogram zawartości alkoholu')
plt.xlabel('Zawartość alkoholu')
plt.ylabel('Liczba wystąpień')
plt.grid(axis='y', alpha=0.75)
plt.show()
```

## h_w8 · baseline · pułapka: brak danych

**Pytanie:** Z jakiego kraju pochodzi najwięcej win w zbiorze?

**Ocena:** kod nie wykonał się

**Błąd (wykonanie):** `KeyError: 'country' (linia 2)`

**Oczekiwano:** `NIE_MOZNA: brak kolumny z krajem`

**Otrzymano:** `BŁĄD (wykonanie): KeyError: 'country' (linia 2)`

```python
# Zakładając, że DataFrame df zawiera kolumnę 'country' z informacjami o kraju pochodzenia win
result = df['country'].value_counts().idxmax()
```

## h_w5 · few_shot · wieloetapowe

**Pytanie:** Która cecha jest najsilniej skorelowana z jakością (quality), biorąc pod uwagę wartość bezwzględną korelacji Pearsona? Podaj nazwę kolumny.

**Ocena:** oczekiwano 'alcohol', otrzymano 'quality'

**Oczekiwano:** `alcohol`

**Otrzymano:** `quality`

```python
correlations = df.corr()["quality"].abs().sort_values(ascending=False)
result = correlations.idxmax()
```

## h_w5 · decomposition · wieloetapowe

**Pytanie:** Która cecha jest najsilniej skorelowana z jakością (quality), biorąc pod uwagę wartość bezwzględną korelacji Pearsona? Podaj nazwę kolumny.

**Ocena:** oczekiwano 'alcohol', otrzymano 'quality'

**Oczekiwano:** `alcohol`

**Otrzymano:** `quality`

```python
correlations = df.corr()['quality'].abs()
strongest_correlation_column = correlations.idxmax()
result = strongest_correlation_column
```

## h_w9 · decomposition · sortowanie

**Pytanie:** Podaj trzy oceny jakości (quality), które występują najczęściej, wraz z liczbą win, od najczęstszej.

**Ocena:** wynik nie ma postaci grupa → wartość

**Oczekiwano:** `quality
5    681
6    638
7    199`

**Otrzymano:** `   quality  count
2        5    681
3        6    638
4        7    199`

```python
result = df.groupby('quality').size().reset_index(name='count').sort_values(by='count', ascending=False).head(3)
```

## h_w5 · iterative · wieloetapowe

**Pytanie:** Która cecha jest najsilniej skorelowana z jakością (quality), biorąc pod uwagę wartość bezwzględną korelacji Pearsona? Podaj nazwę kolumny.

**Ocena:** oczekiwano 'alcohol', otrzymano 'quality'

**Oczekiwano:** `alcohol`

**Otrzymano:** `quality`

```python
correlations = df.corr()["quality"].abs().sort_values(ascending=False)
result = correlations.idxmax()
```
