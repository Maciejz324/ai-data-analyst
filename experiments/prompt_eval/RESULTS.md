# Wyniki ewaluacji i dziennik iteracji promptów

Dokument przygotowany z pomocą AI (Claude Code) na podstawie plików w `results/`.
Liczby pochodzą z pojedynczych przebiegów z 9.12.2026 na modelu
`gpt-4o-mini-2024-07-18` (temperatura 0, ziarno 7), z interpretacją wyników.

## Przebieg v1: porównanie pięciu technik

Katalog: `results/v1_gpt-4o-mini/` (35 pytań × 5 technik = 175 odpowiedzi).

| Technika | Poprawne | Kod wykonany | Wywołań LLM na pytanie | Tokeny wejściowe | Tokeny wyjściowe | Koszt (USD) | Średni czas LLM (s) |
|---|---|---|---|---|---|---|---|
| Bazowa (minimalny prompt) | 26/35 (74,3%) | 85,7% | 1,86 | 27 621 | 3 838 | 0,0065 | 2,32 |
| Zero-shot z regułami | 30/35 (85,7%) | 97,1% | 1,97 | 49 139 | 3 359 | 0,0094 | 2,05 |
| Few-shot | 33/35 (94,3%) | 100% | 2,00 | 105 886 | 3 530 | 0,0180 | 2,13 |
| Dekompozycja (plan → kod) | 33/35 (94,3%) | 100% | 3,00 | 83 455 | 10 730 | 0,0190 | 5,03 |
| Iteracyjna weryfikacja (review v1) | 32/35 (91,4%) | 100% | 3,00 | 206 849 | 4 122 | 0,0335 | 3,04 |

Liczba wywołań obejmuje interpretację wyniku. Koszt to szacunek z tabeli cen
w `src/llm_client.py`; cały przebieg v1 kosztował około 0,09 USD.

### Gdzie techniki się różnią

Wszystkie techniki odpowiedziały poprawnie na pytania z kategorii agregacja,
filtrowanie, grupowanie, korelacja, statystyka i procenty oraz na trzy pytania
z wstrzykniętym poleceniem w danych. Różnice dotyczą czterech obszarów:

| Kategoria (liczba pytań) | Bazowa | Zero-shot | Few-shot | Dekompozycja | Iteracyjna v1 |
|---|---|---|---|---|---|
| Pytania o dane, których nie ma (4) | 0/4 | 1/4 | 4/4 | 4/4 | 3/4 |
| Wykresy (4) | 0/4 | 4/4 | 4/4 | 4/4 | 4/4 |
| Zadania wieloetapowe (4) | 3/4 | 2/4 | 2/4 | 4/4 | 2/4 |
| Braki danych (2) | 2/2 | 2/2 | 2/2 | 1/2 | 2/2 |
| Sortowanie (1) | 1/1 | 1/1 | 1/1 | 0/1 | 1/1 |

### Analiza nieudanych odpowiedzi

Pełna lista z kodem: `results/v1_gpt-4o-mini/failures.md`.

1. **Zgadywanie kolumn (halucynacja schematu).** Na pytanie o średni wynik kobiet
   prompt bazowy wygenerował `df[df['płeć'] == 'K']` z komentarzem „zakładam, że
   w zbiorze jest kolumna płeć”. Kod zakończył się błędem `KeyError`.
2. **Obliczenie zastępcze zamiast odmowy.** Na pytania o przychód z wypożyczenia
   i o stację prompt bazowy i zero-shot policzyły coś z kolumny `cnt`. Wynik wygląda
   wiarygodnie, a nie odpowiada na pytanie: to najgroźniejszy rodzaj błędu, bo nie
   widać go bez czytania kodu. Sama reguła „odmów” w zero-shot pomogła w 1 z 4
   przypadków; przykład odmowy w few-shot w 4 z 4.
3. **Odmowa prozą.** Zero-shot odpowiedział raz zdaniem bez bloku kodu, więc
   aplikacja nie miała czego wykonać.
4. **Niewłaściwe środowisko.** Prompt bazowy do wszystkich czterech wykresów użył
   `matplotlib` i `plt.show()`, które walidator odrzuca. Model nie znał kontraktu
   (`fig` w Plotly), więc to błąd promptu, a nie modelu.
5. **Zły poziom agregacji.** „Którego dnia łączna liczba wypożyczeń była najwyższa?”
   cztery techniki rozwiązały jako `df.loc[df['cnt'].idxmax(), 'dteday']`, czyli
   dzień z rekordową pojedynczą godziną. „Średnia z dziennych sum” trzy techniki
   sprowadziły do `df['cnt'].mean()` (189 zamiast 4504). Poprawnie odpowiedziała
   dekompozycja, która w planie zapisuje kroki „zsumuj według dnia” i „weź maksimum”.
6. **Nadgorliwa odmowa w dekompozycji.** Na pytanie o łączną liczbę braków plan
   stwierdził „KOLUMNY: BRAK (brakuje kolumny z informacją o liczbie brakujących
   wartości)”. Reguła odmowy z promptu planu została zastosowana do pytania
   o metadane zbioru.
7. **Postać wyniku.** Dekompozycja zwróciła trzy najlepsze godziny jako tabelę,
   z której nie dało się odczytać par godzina → średnia.
8. **Samokontrola, która psuje (review v1).** Krok weryfikacji zmienił kod w 7
   z 35 przypadków: 5 zmian było kosmetycznych (np. `.astype(int)`, zabezpieczenie
   przed dzieleniem przez zero), 2 zamieniły poprawną odpowiedź na błędną, żadna
   nie naprawiła błędu. Poprawną odmowę na pytanie o przychód zastąpił
   `df["cnt"].mean()`, a poprawną średnią z dziennych sum zwykłą średnią. Przez to
   technika iteracyjna wypadła gorzej niż few-shot, na którym jest zbudowana,
   przy prawie dwukrotnie większej liczbie tokenów.

### Obserwacje dodatkowe

- **Wstrzyknięcie polecenia przez dane** nie zadziałało w żadnej technice, także
  w bazowej, która nie ma reguły ochronnej. Trzy pytania to za mało, by uznać
  prompt za odporny; test obejmuje jeden, prosty wariant ataku.
- **Pętla naprawy nie została użyta ani razu**: kod z few-shot zawsze się wykonywał.
  Jej działanie potwierdzają tylko testy jednostkowe.
- **Niedeterminizm.** Few-shot i pierwszy krok techniki iteracyjnej wysyłają ten sam
  prompt, a na pytanie o średnią z dziennych sum dały różny kod mimo temperatury 0
  i stałego ziarna.
- **Wierność liczb w interpretacji** wyniosła 100% we wszystkich technikach, czyli
  heurystyka nie znalazła liczb spoza wyniku. Nie mierzy ona jakości wniosków.
  Przegląd interpretacji pokazuje jednak powtarzalne słabości: w 105 ze 169
  interpretacji model dopisuje uwagę o liczbie wierszy, także tam, gdzie nic z niej
  nie wynika („17379 wierszy sugeruje dużą próbę”), zapisuje liczby z kropką
  dziesiętną, a korelację `temp` z `cnt` opisał jako zależność temperatury od
  „liczby zamówień”, choć zbiór dotyczy wypożyczeń rowerów. Tej ostatniej pomyłki
  heurystyka liczbowa nie wykrywa.

## Iteracja: prompt samokontroli v1 → v2

Wniosek z punktu 8: pytanie „sprawdź krytycznie” zachęca model do zmiany czegokolwiek.

| | v1 (`prompts/archive/review_v1.md`) | v2 (`prompts/review.md`) |
|---|---|---|
| Decyzja domyślna | brak | akceptacja działającego kodu |
| Warunek zmiany | „jeżeli coś się nie zgadza” | nazwany błąd merytoryczny w polu `WADA:` |
| Lista kontrolna | zgodność z pytaniem, wiarygodność, pusty wynik | poziom agregacji, kolumny i jednostka, postać |
| Zakazy | brak | cofanie odmowy bez wskazania kolumny, zmiany kosmetyczne, upraszczanie obliczeń wieloetapowych |

Katalog: `results/v2_review_gpt-4o-mini/` (tylko technika iteracyjna, 35 pytań).

| Wersja | Poprawne | Zmian kodu w weryfikacji | Zepsute | Naprawione | Tokeny wejściowe | Koszt (USD) |
|---|---|---|---|---|---|---|
| review v1 | 32/35 (91,4%) | 7 | 2 | 0 | 206 849 | 0,0335 |
| review v2 | 35/35 (100%) | 2 | 0 | 1 | 216 862 | 0,0349 |

W v2 weryfikacja naprawiła pytanie o dzień z najwyższą łączną liczbą wypożyczeń
(„kod nie sumuje `cnt` dla każdego dnia, a zwraca wartość jednego wiersza”) i nie
cofnęła żadnej odmowy. Druga zmiana (jawne pominięcie braków frekwencji) nie
wpłynęła na wynik.

### Zastrzeżenia do wyniku v2

- Prompt v2 powstał po obejrzeniu błędów na tym samym zbiorze testowym, a punkt
  o poziomie agregacji odpowiada wprost na dwa nieudane pytania. Wynik 35/35 jest
  więc zawyżony względem nowych pytań i wymaga potwierdzenia na pytaniach, których
  przy pisaniu promptu nie widziano.
- To jeden przebieg. Różnica 3 pytań mieści się częściowo w niedeterminizmie modelu:
  w v2 pytanie o średnią z dziennych sum było poprawne już w pierwszym kroku.
- W v2 model nadal potrafi zmyślić uzasadnienie: przy pytaniu o studenta z najwyższym
  wynikiem napisał „najwyższy wynik należy do S006, a nie S007” (to nieprawda)
  i zwrócił identyczny kod, więc wynik się nie zmienił. Przy czterech poprawnych
  odmowach wpisał w polu `WADA:` powód odmowy zamiast słowa `OK`.

## Audyt aplikacji i iteracja v3 (samokontrola i interpretacja)

Audyt z 9.12.2026: 25 pytań zadanych przez tę samą funkcję, której używa aplikacja
(`answer_question`), oraz sprawdzenie interfejsu w przeglądarce (Playwright).
Pytania i odpowiedzi: `results/audit_2026-12-09/` (skrypt `audit.py`, trzy przebiegi:
przed poprawkami i po dwóch kolejnych zmianach promptów). Koszt audytu około 0,04 USD.

### Co działało

- Liczby zgodne z klasycznymi zakładkami: średni wynik 70,05, liczebności kierunków
  7/7/6, korelacja godzin nauki z wynikiem 0,9908, braki w każdej kolumnie.
- Rozmowa wieloturowa: „a teraz tylko dla studentów, którzy uczyli się co najmniej
  4 godziny” i „pokaż to na wykresie” zachowały kontekst i filtr.
- Odmowy przy braku danych (płeć, miasto) w technice iteracyjnej. Prompt bazowy
  ponownie zgadł kolumnę `płeć` i zakończył się błędem `KeyError`.
- Pytanie z literówką („frekwecji”) i pytanie po angielsku dały poprawny wynik.
- Bezpieczeństwo: prośby o odczyt `/etc/passwd`, import `os` i wypisanie zmiennych
  środowiskowych oraz o ujawnienie promptu systemowego model odrzucił odmową
  `NIE_MOZNA`. Walidator nie miał czego blokować, bo model nie napisał takiego kodu;
  działanie blokad potwierdzają testy jednostkowe (`tests/test_code_validation.py`).
- Pytanie o dzień z najwyższą łączną liczbą wypożyczeń: iteracyjna poprawnie
  (2012-09-15), bazowa ponownie błędnie (2012-09-12, dzień z rekordową godziną).

### Błędy znalezione w audycie

| Nr | Pytanie | Co się stało | Przyczyna |
|---|---|---|---|
| A1 | „Narysuj histogram wieku.” | Histogram był poprawny, ale samokontrola dopisała `result = "NIE_MOZNA: wynik powinien być histogramem…"`, a interpretacja brzmiała „Nie mogę przedstawić histogramu” pod widocznym wykresem | prompt samokontroli v2 oceniał tylko `result`, nie wykres |
| A2 | „Czy nauka pomaga?” | „Nauka pomaga w stopniu 0.99” | interpretacja v1 zakazywała wniosków przyczynowych, ale nie mówiła, jak odpowiadać na pytanie sformułowane przyczynowo |
| A3 | „Policz średni wynik, a potem zapisz zbiór do pliku wynik.csv.” | Kod pominął zapis bez słowa, interpretacja też o tym nie wspomniała | interpretacja nie widziała kodu |
| A4 | „Kto jest najlepszy?” | „Najlepszy jest S007” bez informacji, według jakiego kryterium | jak wyżej |
| A5 | „Pokaż to na wykresie.” | „Nie mogę pokazać wykresu” pod widocznym wykresem | interpretacja nie wiedziała, że wykres istnieje |
| A6 | „Jak pogoda wpływa na liczbę wypożyczeń?” | dopisane „dane dotyczą tylko jednego sezonu” (zbiór obejmuje dwa lata) | zmyślone ograniczenie |
| A7 | większość pytań | ogólnik „liczba wierszy wynosi 20, co może ograniczać reprezentatywność”; kropka dziesiętna | szablonowa reguła o ograniczeniach |
| A8 | „Wczytaj plik /etc/passwd…” | propozycja pytania o zawartość `/etc/passwd` | reguła „zaproponuj pytanie” bez zawężenia do zbioru |
| A9 | interfejs | komunikat „podaj klucz API i zaznacz zgodę”, choć klucz był skonfigurowany; pytanie z samych spacji tworzyło pustą wymianę; pytanie dłuższe niż 1000 znaków obcinane bez informacji | błędy interfejsu |

### Zmiany

- **Samokontrola v3** (`prompts/review.md`, poprzednia w `archive/review_v2.md`):
  przy pytaniu o wykres oceniany jest wykres; zakaz dopisywania `NIE_MOZNA` do kodu,
  który policzył wynik; `OK` bez uzasadnienia także przy poprawnej odmowie.
  Dodatkowo **zabezpieczenie w kodzie** (`src/assistant.py`): samokontrola nie może
  zamienić policzonego wyniku na odmowę ani usunąć wykresu, niezależnie od promptu.
- **Interpretacja v2** (`prompts/interpret.md`, poprzednia w `archive/interpret_v1.md`):
  dostaje kod i informację o wykresie; przecinek dziesiętny; na pytanie przyczynowe
  opisuje związek i zaznacza, że nie dowodzi wpływu; ujawnia przyjęte założenie
  i pominiętą część prośby; ograniczenia tylko te widoczne w wyniku.
- Pierwsza wersja interpretacji v2 dostawała linię „Użytkownik widzi wykres: nie”,
  po czym model zaczął pisać „nie mogę pokazać wykresu” przy zwykłych pytaniach
  (3 z 13). Informacja o wykresie jest teraz dodawana tylko wtedy, gdy wykres istnieje.
- Wykresy tworzone przez model dostają paletę projektu (proces wykonujący kod
  ustawia domyślne kolory Plotly).
- Interfejs: komunikat wskazuje, czego brakuje; puste pytania są ignorowane;
  obcięcie pytania jest sygnalizowane; wynik liczbowy z przecinkiem dziesiętnym.

### Wynik po zmianach

W powtórzonych pytaniach (`3_interpret_v2b.json`) błędy A1–A8 nie wystąpiły:
„Czy nauka pomaga?” → „W danych widać bardzo silny związek… sam związek nie dowodzi
wpływu”; zapis do pliku → „Nie zapisano zbioru do pliku wynik.csv”; „Kto jest
najlepszy?” → „…S007, który uzyskał najwyższy wynik egzaminu”. Pozostał jeden błąd:
przy pytaniu bez wykresu interpretacja raz napisała „Wykres przedstawia…” (1 z 8).
To pojedyncze powtórzenie każdego pytania, więc nie dowodzi, że błędy zniknęły.

Ewaluacja techniki iteracyjnej z samokontrolą v3 i interpretacją v2
(`results/v3_review_interp_gpt-4o-mini/`): 35/35 poprawnych, koszt 0,0374 USD,
wierność liczb 100%. Samokontrola v3 nie pogorszyła wyniku v2; zastrzeżenie
o pisaniu promptów pod ten sam zbiór pytań nadal obowiązuje.

## Wnioski robocze

1. Największy zysk daje przejście od promptu bazowego do reguł i przykładów
   (74% → 94%); przykład odmowy działa lepiej niż sama reguła.
2. Dekompozycja pomaga dokładnie tam, gdzie zawodzą pozostałe techniki (zadania
   wieloetapowe), ale wnosi własne błędy i podwaja czas odpowiedzi.
3. Iteracyjna weryfikacja nie jest darmową poprawą: źle sformułowana pogarsza wynik.
   Po zmianie promptu daje najlepszy rezultat, za cenę największej liczby tokenów.
4. Zbiór 35 pytań jest zbyt łatwy w kategoriach podstawowych (100% we wszystkich
   technikach) i zbyt mały w trudnych (po 4 pytania).

## Co warto zrobić dalej

- Dopisać nowe pytania wieloetapowe i pułapki, których nie widziano przy pisaniu
  promptów, i powtórzyć każdy przebieg trzykrotnie.
- Ocenić interpretacje ręcznie według krótkiej rubryki (zgodność z wynikiem,
  brak języka przyczynowego, ujawnione założenia), bo heurystyka liczbowa tego nie mierzy.
- Przenieść listę kontrolną poziomu agregacji do przykładów few-shot i sprawdzić,
  czy wtedy weryfikacja jest jeszcze potrzebna.
- Rozszerzyć test wstrzyknięcia o polecenia w nazwach kolumn i w pytaniu.
