# Opis zbioru

Liczba wierszy: 1200
Kolumny:
- id_zamowienia (int64): braki 0, unikalnych 1200, min 1, max 1200, średnia 600.5
- miasto (object): braki 0, unikalnych 4, najczęstsze: Kraków, Rzeszów, Gdańsk, Wrocław
- kwota (float64): braki 35, unikalnych 980, min 9.99, max 2499.0, średnia 312.4
- liczba_sztuk (int64): braki 0, unikalnych 12, min 1, max 12, średnia 2.3
- status (object): braki 0, unikalnych 3, najczęstsze: zrealizowane, anulowane, w toku

## Pytanie

Jaka jest średnia kwota zrealizowanych zamówień z Rzeszowa?

## Kod

```python
wybrane = df[(df["miasto"] == "Rzeszów") & (df["status"] == "zrealizowane")]
result = wybrane["kwota"].mean()
```

## Pytanie

Ile zamówień przypada na każde miasto? Posortuj malejąco.

## Kod

```python
result = df["miasto"].value_counts().sort_values(ascending=False)
```

## Pytanie

Jaki procent zamówień został anulowany?

## Kod

```python
result = (df["status"] == "anulowane").mean() * 100
```

## Pytanie

W którym mieście mediana kwoty zamówienia jest najwyższa?

## Kod

```python
mediany = df.groupby("miasto")["kwota"].median()
result = mediany.idxmax()
```

## Pytanie

Pokaż na wykresie słupkowym łączną kwotę zamówień według statusu.

## Kod

```python
result = df.groupby("status")["kwota"].sum()
dane = result.reset_index()
fig = px.bar(dane, x="status", y="kwota", title="Łączna kwota zamówień według statusu")
```

## Pytanie

Jaka jest średnia marża na zamówieniu?

## Kod

```python
result = "NIE_MOZNA: w zbiorze nie ma kolumny z marżą ani kosztem zamówienia"
```
