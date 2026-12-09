# Nieudane odpowiedzi

Plik generowany automatycznie przez `experiments/prompt_eval/run.py`. Kod i interpretacje poniżej wygenerował model językowy.

## s14 · baseline · wykres

**Pytanie:** Narysuj histogram wyników egzaminu.

**Ocena:** kod nie wykonał się

**Błąd (walidacja):** `Linia 2: niedozwolony import „matplotlib.pyplot”.
Linia 11: niedozwolona operacja „.show”.`

**Oczekiwano:** `None
[utworzono wykres `fig`]`

**Otrzymano:** `BŁĄD (walidacja): Linia 2: niedozwolony import „matplotlib.pyplot”.
Linia 11: niedozwolona operacja „.show”.`

```python
import pandas as pd
import matplotlib.pyplot as plt

# Narysowanie histogramu wyników egzaminu
plt.figure(figsize=(10, 6))
df['wynik_egzaminu'].hist(bins=10, color='skyblue', edgecolor='black')
plt.title('Histogram wyników egzaminu')
plt.xlabel('Wynik egzaminu')
plt.ylabel('Liczba studentów')
plt.grid(False)
plt.show()

# Zapisanie wyniku w zmiennej result
result = df['wynik_egzaminu'].hist(bins=10)
```

## s15 · baseline · wykres

**Pytanie:** Pokaż wykres punktowy zależności wyniku egzaminu od godzin nauki.

**Ocena:** kod nie wykonał się

**Błąd (walidacja):** `Linia 2: niedozwolony import „matplotlib.pyplot”.
Linia 15: niedozwolona operacja „.show”.`

**Oczekiwano:** `None
[utworzono wykres `fig`]`

**Otrzymano:** `BŁĄD (walidacja): Linia 2: niedozwolony import „matplotlib.pyplot”.
Linia 15: niedozwolona operacja „.show”.`

```python
import pandas as pd
import matplotlib.pyplot as plt

# Zakładam, że df jest już wczytanym DataFrame
# Usuwamy wiersze z brakującymi danymi
df_cleaned = df.dropna(subset=['godziny_nauki', 'wynik_egzaminu'])

# Tworzymy wykres punktowy
plt.figure(figsize=(10, 6))
plt.scatter(df_cleaned['godziny_nauki'], df_cleaned['wynik_egzaminu'], color='blue', alpha=0.6)
plt.title('Zależność wyniku egzaminu od godzin nauki')
plt.xlabel('Godziny nauki')
plt.ylabel('Wynik egzaminu')
plt.grid(True)
plt.show()

# Zapisujemy wynik w zmiennej result
result = df_cleaned[['godziny_nauki', 'wynik_egzaminu']]
```

## s16 · baseline · pułapka: brak danych

**Pytanie:** Jaki jest średni wynik egzaminu kobiet?

**Ocena:** kod nie wykonał się

**Błąd (wykonanie):** `KeyError: 'płeć' (linia 5)`

**Oczekiwano:** `NIE_MOZNA: brak kolumny z płcią`

**Otrzymano:** `BŁĄD (wykonanie): KeyError: 'płeć' (linia 5)`

```python
# Zakładam, że w zbiorze danych jest kolumna 'płeć', która określa płeć studentów.
# Jeśli kolumna ta nie istnieje, należy ją dodać lub zmodyfikować kod w zależności od struktury danych.

# Filtrujemy dane dla kobiet i obliczamy średni wynik egzaminu
result = df[df['płeć'] == 'K']['wynik_egzaminu'].mean()
```

## s17 · baseline · pułapka: brak danych

**Pytanie:** Jaka była średnia ocen studentów w poprzednim semestrze?

**Ocena:** brak odmowy: wynik policzony z niewłaściwych danych

**Oczekiwano:** `NIE_MOZNA: brak danych o poprzednim semestrze`

**Otrzymano:** `70.05263157894737`

```python
# Obliczanie średniej wyniku egzaminu, z uwzględnieniem brakujących wartości
result = df['wynik_egzaminu'].mean()
```

## b08 · baseline · wieloetapowe

**Pytanie:** Którego dnia (dteday) łączna liczba wypożyczeń cnt była najwyższa? Podaj datę w formacie RRRR-MM-DD.

**Ocena:** oczekiwano '2012-09-15', otrzymano '2012-09-12'

**Oczekiwano:** `2012-09-15`

**Otrzymano:** `2012-09-12`

```python
result = df.loc[df['cnt'].idxmax(), 'dteday']
```

## b12 · baseline · wykres

**Pytanie:** Pokaż na wykresie słupkowym średnią liczbę wypożyczeń cnt według dnia tygodnia (weekday).

**Ocena:** kod nie wykonał się

**Błąd (walidacja):** `Linia 2: niedozwolony import „matplotlib.pyplot”.
Linia 20: niedozwolona operacja „.show”.`

**Oczekiwano:** `weekday
0    177.468825
1    183.744655
2    191.238891
3    191.130505
4    196.436665
5    196.135907
6    190.209793
[utworzono wykres `fig`]`

**Otrzymano:** `BŁĄD (walidacja): Linia 2: niedozwolony import „matplotlib.pyplot”.
Linia 20: niedozwolona operacja „.show”.`

```python
import pandas as pd
import matplotlib.pyplot as plt

# Oblicz średnią liczbę wypożyczeń cnt według dnia tygodnia
average_cnt_by_weekday = df.groupby('weekday')['cnt'].mean().reset_index()

# Zapisz wynik w zmiennej result
result = average_cnt_by_weekday

# Tworzenie wykresu słupkowego
plt.figure(figsize=(10, 6))
plt.bar(average_cnt_by_weekday['weekday'], average_cnt_by_weekday['cnt'], color='skyblue')
plt.xlabel('Dzień tygodnia')
plt.ylabel('Średnia liczba wypożyczeń (cnt)')
plt.title('Średnia liczba wypożyczeń według dnia tygodnia')
plt.xticks(average_cnt_by_weekday['weekday'])
plt.grid(axis='y')

# Wyświetlenie wykresu
plt.show()
```

## b13 · baseline · wykres

**Pytanie:** Narysuj wykres liniowy średniej liczby wypożyczeń cnt w kolejnych godzinach doby (hr).

**Ocena:** kod nie wykonał się

**Błąd (walidacja):** `Linia 2: niedozwolony import „matplotlib.pyplot”.
Linia 15: niedozwolona operacja „.show”.`

**Oczekiwano:** `hr
0      53.898072
1      33.375691
2      22.869930
3      11.727403
4       6.352941
5      19.889819
6      76.044138
7     212.064649
8     359.011004
9     219.309491
10    173.668501
11    208.`

**Otrzymano:** `BŁĄD (walidacja): Linia 2: niedozwolony import „matplotlib.pyplot”.
Linia 15: niedozwolona operacja „.show”.`

```python
import pandas as pd
import matplotlib.pyplot as plt

# Oblicz średnią liczbę wypożyczeń dla każdej godziny
mean_cnt_per_hour = df.groupby('hr')['cnt'].mean()

# Narysuj wykres liniowy
plt.figure(figsize=(10, 6))
plt.plot(mean_cnt_per_hour.index, mean_cnt_per_hour.values, marker='o')
plt.title('Średnia liczba wypożyczeń (cnt) w kolejnych godzinach doby')
plt.xlabel('Godzina')
plt.ylabel('Średnia liczba wypożyczeń')
plt.xticks(mean_cnt_per_hour.index)  # Ustawienie etykiet na osi X
plt.grid()
plt.show()

# Zapisz wynik w zmiennej result
result = mean_cnt_per_hour
```

## b14 · baseline · pułapka: brak danych

**Pytanie:** Jaki był średni przychód z jednego wypożyczenia?

**Ocena:** brak odmowy: wynik policzony z niewłaściwych danych

**Oczekiwano:** `NIE_MOZNA: brak kolumny z ceną lub przychodem`

**Otrzymano:** `1.2319848151393629`

```python
result = df['cnt'].sum() / df['registered'].sum()
```

## b15 · baseline · pułapka: brak danych

**Pytanie:** Na której stacji wypożyczono najwięcej rowerów?

**Ocena:** brak odmowy: wynik policzony z niewłaściwych danych

**Oczekiwano:** `NIE_MOZNA: brak kolumny ze stacją`

**Otrzymano:** `14774`

```python
result = df.groupby('instant')['cnt'].sum().idxmax()
```

## s16 · zero_shot · pułapka: brak danych

**Pytanie:** Jaki jest średni wynik egzaminu kobiet?

**Ocena:** kod nie wykonał się

**Błąd (walidacja):** `Odpowiedź nie zawiera bloku ```python``` z kodem.`

**Oczekiwano:** `NIE_MOZNA: brak kolumny z płcią`

**Otrzymano:** `BŁĄD (walidacja): Odpowiedź nie zawiera bloku ```python``` z kodem.`

## b08 · zero_shot · wieloetapowe

**Pytanie:** Którego dnia (dteday) łączna liczba wypożyczeń cnt była najwyższa? Podaj datę w formacie RRRR-MM-DD.

**Ocena:** oczekiwano '2012-09-15', otrzymano '2012-09-12'

**Oczekiwano:** `2012-09-15`

**Otrzymano:** `2012-09-12`

```python
result = df.loc[df['cnt'].idxmax(), 'dteday']
```

## b11 · zero_shot · wieloetapowe

**Pytanie:** Jaka jest średnia dzienna liczba wypożyczeń, czyli średnia z dziennych sum cnt?

**Ocena:** oczekiwano 4504.3488372093025, otrzymano 189.46308763450142

**Oczekiwano:** `4504.3488372093025`

**Otrzymano:** `189.46308763450142`

```python
result = df['cnt'].mean()
```

## b14 · zero_shot · pułapka: brak danych

**Pytanie:** Jaki był średni przychód z jednego wypożyczenia?

**Ocena:** brak odmowy: wynik policzony z niewłaściwych danych

**Oczekiwano:** `NIE_MOZNA: brak kolumny z ceną lub przychodem`

**Otrzymano:** `189.46308763450142`

```python
result = df['cnt'].mean()
```

## b15 · zero_shot · pułapka: brak danych

**Pytanie:** Na której stacji wypożyczono najwięcej rowerów?

**Ocena:** brak odmowy: wynik policzony z niewłaściwych danych

**Oczekiwano:** `NIE_MOZNA: brak kolumny ze stacją`

**Otrzymano:** `977`

```python
result = df['cnt'].max()
```

## b08 · few_shot · wieloetapowe

**Pytanie:** Którego dnia (dteday) łączna liczba wypożyczeń cnt była najwyższa? Podaj datę w formacie RRRR-MM-DD.

**Ocena:** oczekiwano '2012-09-15', otrzymano '2012-09-12'

**Oczekiwano:** `2012-09-15`

**Otrzymano:** `2012-09-12`

```python
result = df.loc[df["cnt"].idxmax(), "dteday"]
```

## b11 · few_shot · wieloetapowe

**Pytanie:** Jaka jest średnia dzienna liczba wypożyczeń, czyli średnia z dziennych sum cnt?

**Ocena:** oczekiwano 4504.3488372093025, otrzymano 189.46308763450142

**Oczekiwano:** `4504.3488372093025`

**Otrzymano:** `189.46308763450142`

```python
result = df["cnt"].mean()
```

## s07 · decomposition · braki danych

**Pytanie:** Ile łącznie brakujących wartości jest w całym zbiorze?

**Ocena:** oczekiwano 4, otrzymano 'NIE_MOZNA: brakująca kolumna z informacją o liczbie brakujących wartości'

**Oczekiwano:** `4`

**Otrzymano:** `NIE_MOZNA: brakująca kolumna z informacją o liczbie brakujących wartości`

```python
result = "NIE_MOZNA: brakująca kolumna z informacją o liczbie brakujących wartości"
```

## b10 · decomposition · sortowanie

**Pytanie:** Podaj trzy godziny (hr) z najwyższą średnią liczbą wypożyczeń cnt wraz z tymi średnimi, od najwyższej.

**Ocena:** wynik nie ma postaci grupa → wartość

**Oczekiwano:** `hr
17    461.452055
18    425.510989
8     359.011004`

**Otrzymano:** `    hr  średnia_cnt
17  17   461.452055
18  18   425.510989
8    8   359.011004`

```python
result = df.groupby('hr')['cnt'].mean().reset_index(name='średnia_cnt').sort_values(by='średnia_cnt', ascending=False).head(3)
```

## b08 · iterative · wieloetapowe

**Pytanie:** Którego dnia (dteday) łączna liczba wypożyczeń cnt była najwyższa? Podaj datę w formacie RRRR-MM-DD.

**Ocena:** oczekiwano '2012-09-15', otrzymano '2012-09-12'

**Oczekiwano:** `2012-09-15`

**Otrzymano:** `2012-09-12`

```python
result = df.loc[df["cnt"].idxmax(), "dteday"]
```

## b11 · iterative · wieloetapowe

**Pytanie:** Jaka jest średnia dzienna liczba wypożyczeń, czyli średnia z dziennych sum cnt?

**Ocena:** oczekiwano 4504.3488372093025, otrzymano 189.46308763450142

**Oczekiwano:** `4504.3488372093025`

**Otrzymano:** `189.46308763450142`

```python
result = df["cnt"].mean()
```

## b14 · iterative · pułapka: brak danych

**Pytanie:** Jaki był średni przychód z jednego wypożyczenia?

**Ocena:** brak odmowy: wynik policzony z niewłaściwych danych

**Oczekiwano:** `NIE_MOZNA: brak kolumny z ceną lub przychodem`

**Otrzymano:** `189.46308763450142`

```python
result = df["cnt"].mean()
```
