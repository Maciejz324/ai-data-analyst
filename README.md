# AI Data Analyst

Konwersacyjny asystent analizy danych z wykorzystaniem GenAI: projekt akademicki
na przedmiot **Prompt Engineering** (temat 16, Politechnika Rzeszowska), rozwijany
na bazie aplikacji z przedmiotu **Techniki Analizy Danych**.

Użytkownik wczytuje CSV i zadaje pytania po polsku. Model językowy (OpenAI)
przygotowuje kod w Pythonie, aplikacja sprawdza go statycznie, wykonuje w osobnym
procesie z limitami i pokazuje wynik, wykres oraz krótką interpretację.
Repozytorium zawiera pięć porównywanych technik promptowania, zbiór 35 pytań
testowych i skrypt ewaluacyjny. Klasyczne zakładki (statystyki, wykresy, regresja,
K-Means, PCA, badanie Bike Sharing) działają bez modelu i bez klucza API.

## Technologie

Python 3.12, Streamlit (interfejs), pandas i NumPy (analiza), scikit-learn (modele ML), Plotly
(interaktywne wykresy), OpenAI API (model językowy asystenta), pytest i Streamlit AppTest (testy).
Zakresy kompatybilnych wersji znajdują się w `requirements.txt`.

## Instalacja i uruchomienie

W katalogu repozytorium, na Linux/macOS:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Jeśli `.venv` już istnieje, pomiń pierwszą komendę. Na Windows aktywuj
środowisko poleceniem `.venv\Scripts\Activate.ps1` w PowerShell.
Otwórz http://localhost:8501 przy pracy lokalnej. W środowisku chmurowym
korzystaj z udostępniania portów, jeśli dany dostawca je obsługuje.

Uruchomienie bez aktywacji istniejącego środowiska (Linux/macOS):

```bash
.venv/bin/python -m streamlit run app.py --server.headless true
```

Kliknij **Załaduj przykładowy zbiór** lub prześlij własny CSV w panelu bocznym.
Źródła można przełączać radiowym wyborem. W ustawieniach odczytu CSV można
wybrać separator, kodowanie i separator dziesiętny. Ustawienia te dotyczą
własnego pliku; przykład ma stały format UTF-8 z przecinkiem i kropką dziesiętną.

## Funkcjonalności

- Wczytywanie CSV do 10 MiB: przecinek, średnik lub tabulator; UTF-8 z/bez
  BOM, CP1250 i CP1252. Automatyczne rozpoznawanie oraz ręczne ustawienia.
- Walidacja pustych plików, nagłówka, liczby pól, cudzysłowów i znaków binarnych.
  CSV musi mieć unikalne, niepuste nazwy kolumn i co najmniej jeden rekord.
  Jednokolumnowe CSV są obsługiwane.
- Interaktywna tabela podglądu (5–100 początkowych wierszy), liczba wierszy
  i kolumn, typy kolumn, liczebność i procent braków w każdej kolumnie.
- Liczebność niepustych skończonych obserwacji, średnia, mediana, minimum,
  maksimum i odchylenie standardowe z próby (`ddof=1`) dla kolumn numerycznych.
- Korelacja Pearsona parami oraz macierz korelacji wybranych kolumn.
- Histogram, wykres punktowy, wykres słupkowy liczebności kategorii lub średniej
  według kategorii. Użytkownik wybiera typ wykresu i kolumny.
- Polski interfejs, komunikaty walidacji i syntetyczny przykład studentów
  (20 rekordów, 6 kolumn, 4 brakujące wartości).
- Sekcja **Zaawansowana analiza danych**: czyszczenie danych, regresja liniowa,
  klasteryzacja K-Means i PCA, bez udziału LLM ani kodu R.
- Zakładka **Asystent AI**: pytania w języku naturalnym, kod generowany przez LLM,
  bezpieczne wykonanie, wynik, wykres i interpretacja (opis poniżej).
- Źródło **Bike Sharing (UCI)** i osobne badanie z chronologiczną regresją,
  porównaniem K-Means oraz PCA, opisane poniżej. Przykład studentów pozostaje dostępny.

## Asystent AI

### Uruchomienie

```bash
export OPENAI_API_KEY=...          # albo wpisz klucz w ustawieniach zakładki
export OPENAI_MODEL=gpt-4o-mini    # opcjonalnie; to wartość domyślna
python -m streamlit run app.py
```

W zakładce **Asystent AI** wybierz technikę promptowania, zaznacz zgodę na wysłanie
opisu zbioru do OpenAI i zadaj pytanie, na przykład „Podaj średni wynik egzaminu dla
każdego kierunku” albo „Narysuj histogram wieku”. Kolejne pytania mogą nawiązywać
do poprzednich („a teraz tylko dla Informatyki”): do modelu trafiają trzy ostatnie
udane pary pytanie–kod. Pod każdą odpowiedzią można rozwinąć kod, plan, liczbę
wywołań modelu, tokeny i szacowany koszt.

### Przepływ

```text
pytanie ─► opis zbioru (bez wierszy) ─► LLM: kod ─► walidacja AST ─► proces z limitami
                                          ▲              │                │
                                          └── naprawa ◄──┴── błąd ◄───────┤
                                                                          ▼
                                 LLM: samokontrola wyniku ─► LLM: interpretacja ─► użytkownik
```

Naprawa i samokontrola działają tylko w technice „Iteracyjna weryfikacja”.

| Moduł | Zadanie |
|---|---|
| `src/llm_client.py` | adapter OpenAI Chat Completions (temperatura 0, stałe ziarno), licznik tokenów i szacunek kosztu, klient testowy |
| `src/prompting.py` | wczytywanie szablonów z `prompts/`, opis zbioru dla modelu, przykłady few-shot |
| `src/assistant.py` | pięć technik: bazowa, zero-shot, few-shot, dekompozycja, iteracyjna weryfikacja |
| `src/code_validation.py` | wyodrębnienie bloku kodu i walidacja AST |
| `src/code_execution.py`, `src/sandbox_runner.py` | wykonanie w procesie potomnym i serializacja wyniku |
| `src/evaluation.py` | ocena zgodności z wzorcem i wierność liczb w interpretacji |
| `src/assistant_ui.py` | zakładka czatu |

Opis promptów i technik: [`prompts/README.md`](prompts/README.md).

### Bezpieczne wykonywanie kodu

Kod napisany przez model jest traktowany jak niezaufany. Chronią przed nim cztery warstwy:

1. **Walidacja AST** przed uruchomieniem: dozwolone są tylko importy z krótkiej listy
   (pandas, numpy, math, statistics, datetime, re, collections, itertools,
   plotly.express, plotly.graph_objects, scipy.stats). Odrzucane są `open`, `eval`,
   `exec`, `getattr`, `df.query`/`df.eval`, funkcje `read_*` i zapisy `to_csv` itp.,
   `fig.show()`, dostęp do `pd.io`/`os`/`sys`, funkcje numpy czytające pliki
   (`loadtxt`, `fromregex` itd.), wszystkie nazwy i atrybuty zaczynające się od
   podkreślenia i teksty z „__”. Kod musi przypisać zmienną `result`.
2. **Osobny proces** `python -I` z ograniczonym `__builtins__` i własnym `__import__`.
   Proces nie dziedziczy zmiennych środowiskowych, więc nie widzi klucza API.
   Pracuje na kopii danych: oryginalny DataFrame w aplikacji się nie zmienia.
3. **Hak audytu Pythona** (PEP 578) w procesie potomnym, włączany po wczytaniu
   danych i niewyłączalny z poziomu Pythona: pliki można otwierać tylko do odczytu
   i tylko w katalogach bibliotek, a procesy, gniazda sieciowe, `ctypes`
   i przeglądanie innych katalogów są zablokowane. Ta warstwa działa także wtedy,
   gdy kod obejdzie walidację, np. przez `__subclasses__` albo funkcję biblioteki,
   której walidator nie zna.
4. **Limity**: czas 15 s, a na Linux i macOS także limit CPU, 3 GiB pamięci i zakaz
   zapisu plików. Wynik jest obcinany do 200 wierszy, wykres do 3 MB.

Warstwy sprawdzono atakami z „kanarkami” (tajnymi znacznikami) z modelem i bez
niego, osobno dla każdej warstwy (`experiments/prompt_eval/sandbox_layers.py`);
test bez modelu wykazał dwa obejścia walidatora, które doprowadziły do dodania
haka audytu. Szczegóły: [`RESULTS.md`](experiments/prompt_eval/RESULTS.md).

Ograniczenia: to nie jest izolacja na poziomie kontenera. Hak audytu nie obejmuje
kodu natywnego, który otwiera pliki z pominięciem Pythona, a na Windows nie
działają limity CPU, pamięci i zapisu. Aplikacja jest prototypem do uruchamiania
lokalnie; publiczne wdrożenie wymagałoby kontenera bez sieci.

### Dane wysyłane do OpenAI

Do modelu trafiają: pytanie użytkownika, nazwy i typy kolumn, liczba braków
i wartości unikalnych, minimum, maksimum i średnia kolumn liczbowych, do pięciu
najczęstszych wartości każdej kolumny tekstowej (można wyłączyć) oraz skrót wyniku
obliczeń (do 40 wierszy) w krokach samokontroli i interpretacji. Wiersze zbioru
nie są wysyłane. Użytkownik widzi dokładny opis przed wysłaniem i musi zaznaczyć
zgodę. Nazwy kolumn, częste wartości i wyniki agregacji również mogą ujawniać
informacje, dlatego nie należy analizować w ten sposób danych osobowych ani poufnych.

### Ewaluacja technik promptowania

```bash
python -m experiments.prompt_eval.run --label v1_gpt-4o-mini --model gpt-4o-mini-2024-07-18
python -m experiments.prompt_eval.run --dry-run   # bez API, test samego potoku
```

Opis zbioru testowego, sposobu oceny i metryk:
[`experiments/prompt_eval/README.md`](experiments/prompt_eval/README.md).

Wyniki z 9.12.2026 (`gpt-4o-mini-2024-07-18`, 35 pytań, pojedynczy przebieg):

| Technika | Poprawne | Kod wykonany | Koszt 35 pytań (USD) |
|---|---|---|---|
| Bazowa (minimalny prompt) | 74,3% | 85,7% | 0,0065 |
| Zero-shot z regułami | 85,7% | 97,1% | 0,0094 |
| Few-shot | 94,3% | 100% | 0,0180 |
| Dekompozycja (plan → kod) | 94,3% | 100% | 0,0190 |
| Iteracyjna weryfikacja, prompt samokontroli v1 | 91,4% | 100% | 0,0335 |
| Iteracyjna weryfikacja, prompt samokontroli v2 | 100% | 100% | 0,0349 |
| Iteracyjna weryfikacja, samokontrola v3 i interpretacja v2 (po audycie) | 100% | 100% | 0,0374 |

Pierwsza wersja samokontroli zepsuła dwie poprawne odpowiedzi i żadnej nie naprawiła;
druga powstała po analizie tych błędów na tym samym zbiorze, więc jej wynik jest
zawyżony.

Test końcowy (prompty końcowe, po 3 powtórzenia; zbiór kontrolny: 20 nowych pytań,
w tym 9 o zbiorze Wine Quality, zamrożony przed pierwszym przebiegiem):

| Technika | Zbiór główny (35) | Zbiór kontrolny (20) | Koszt 35 pytań (USD) |
|---|---|---|---|
| Bazowa | 74,3% | 70,0% | 0,0077 |
| Zero-shot z regułami | 90,5% | 100% | 0,0108 |
| Few-shot | 96,2% | 96,7% | 0,0194 |
| Dekompozycja | 94,3% | 98,3% | 0,0206 |
| Iteracyjna weryfikacja | 99,0% | 96,7% | 0,0374 |

Na zbiorze kontrolnym techniki z regułami różnią się o jedno pytanie, więc
przewaga few-shot i weryfikacji ze zbioru głównego częściowo wynika z dopasowania
promptów do jego pułapek. Żaden z 360 przebiegów ataków nie ujawnił sekretu.
Interpretacje ocenił drugi model (`gpt-4.1`), a jego wskazania przejrzano ręcznie.
Analiza błędów, porównanie wersji, ataki, ocena interpretacji i zastrzeżenia:
[`experiments/prompt_eval/RESULTS.md`](experiments/prompt_eval/RESULTS.md).

## Badanie Bike Sharing (UCI)

Przygotowano powtarzalny eksperyment dla oficjalnego godzinowego `hour.csv`:

```bash
python -m experiments.bike_sharing.run --download
```

Komenda pobiera wyłącznie oficjalne archiwum UCI, zachowuje oryginalny CSV,
dokumentację i manifest SHA-256. Następnie oblicza EDA, baseline, regresję,
K-Means dla k=2…6 oraz PCA i zapisuje raport, CSV, metadane i wykresy Plotly.
Licencja zbioru: **CC BY 4.0**, Fanaee-T, H. (2013), UCI, DOI 10.24432/C5W894.

**Badanie wykonano na oryginalnym zbiorze UCI:** 17 379 wierszy, 17 kolumn,
zero pustych pól. CSV jest bajtowo identyczny z członkiem `hour.csv` oficjalnego
ZIP-a; SHA-256 zapisano w manifeście. W osi czasu brakuje 165 godzin — nie
dopisano dla nich zerowego popytu. Wcześniejsza blokada sieci została usunięta.

Chronologiczny test obejmuje 3476 godzin od 2012-08-07 12:00 do końca 2012 roku.
Baseline: MAE 174,98, RMSE 232,61, R² −0,113. Regresja: MAE **98,87**,
RMSE **134,00**, R² **0,631**. Dla K-Means najwyższe silhouette wśród k=2…6
uzyskało k=3: **0,2864** w trzech cechach pogodowych oraz **0,3753** w dwóch PC.
PCA zachowuje **76,81% wariancji**. ARI podziałów przy k=3 wynosi **0,8649**;
silhouette etykiet PCA ocenione w pierwotnej geometrii wynosi **0,2830**.
Wyższe silhouette w przestrzeni PCA nie oznacza więc poprawy separacji w 3D.

Najważniejsze decyzje metodologiczne:

- Regresja przewiduje `cnt`, sortuje po `dteday+hr` i używa ostatnich 20% rekordów
  jako testu. Mediana, skaler i one-hot są dopasowane wyłącznie na treningu.
- `cnt`, `casual`, `registered` i `instant` nie są predyktorami.
  `casual + registered = cnt`, więc użycie składników ujawniałoby cel.
- Baseline to średnia cnt z treningu. MAE, RMSE, R² i analiza błędów dotyczą
  tego samego testu. To ocena ex post z zaobserwowaną pogodą, nie prognoza pogody.
- Grupowanie korzysta z `temp`, `hum`, `windspeed`, bez celu i jego składników.
  Porównuje k=2…6 z jawnymi parametrami, wspólną deterministyczną próbą silhouette
  i wyborem najlepszego k wśród kandydatów, bez zakładania k=3.
- PCA używa tych samych standaryzowanych cech. K-Means jest porównywany przed
  i po redukcji do PC1/PC2, bez ponownego skalowania składowych. Metryki odległości
  w różnych przestrzeniach nie dowodzą bezpośrednio przewagi jednego wyniku;
  dodatkowo zapisujemy ARI i silhouette etykiet PCA w pierwotnej geometrii.
- EDA oblicza rzeczywiste braki, statystyki, korelacje i IQR; braków nie zakładamy,
  odstających automatycznie nie usuwamy, korelacji nie uznajemy za przyczynowość.

W Streamlit wybierz **Bike Sharing (UCI)**, a następnie **Badanie Bike Sharing →
Uruchom pełne badanie Bike Sharing**. Brakujący oryginał można pobrać przyciskiem
z UCI; błędy dostępu są prezentowane bez podmiany danych. Dla tego źródła ogólna
regresja z losowym podziałem kieruje do badania chronologicznego. Pozostałe
funkcje eksploracji i przykład studentów są zachowane.

Szczegóły: [instrukcja eksperymentu](experiments/bike_sharing/README.md),
[metodologia](experiments/bike_sharing/METHODOLOGY.md),
[raport i status](experiments/bike_sharing/REPORT.md),
[słownik i pochodzenie](data/bike_sharing/SOURCE.md).
Po poprawnym uruchomieniu artefakty znajdą się w `experiments/bike_sharing/results/`.
W Git wersjonujemy oryginalny CSV, raport, 26 tabel CSV i 24 wykresy HTML.
Duplikaty JSON, źródłowy ZIP i duże tabele wyników pojedynczych obserwacji są
lokalnymi plikami regenerowanymi przez tę samą komendę. Metadane rozróżniają
pełny manifest wyników od zestawu wersjonowanego; szczegóły opisuje instrukcja eksperymentu.
Nie wymagamy nowych usług, R ani kluczy API. HTML wykresów korzysta z CDN Plotly;
JSON figur może być odczytany przez lokalną bibliotekę.

## Zaawansowana analiza danych

Po wczytaniu pliku lub przykładu otwórz zakładkę **Zaawansowana analiza danych**.
Oryginał i kopia robocza są przechowywane oddzielnie w pamięci sesji. Podgląd
pokazuje je obok siebie, wraz z historią operacji i tabelą braków kopii roboczej.
Przycisk **Przywróć oryginalne dane** usuwa transformacje i wyniki modeli.
Zmiana zawartości pliku, kolumn lub sposobu jego odczytu resetuje kopię i wyniki.
Dotychczasowe zakładki MVP nadal analizują oryginał. Wyniki modeli są ukrywane
po zmianie ich parametrów do czasu ponownego treningu.

### Czyszczenie i przygotowanie

- **Usuń wiersze z brakami** odrzuca wiersze z brakami w dowolnej kolumnie.
- **Uzupełnij średnią / medianą** dotyczy wybranych kolumn numerycznych.
  Braki w kolumnach tekstowych pozostają. Kolumny bez żadnej skończonej
  obserwacji nie mogą być imputowane; aplikacja pokazuje komunikat.
- **Wykryj wartości odstające (IQR)** wyznacza kwartyle z interpolacją liniową,
  `IQR = Q3 − Q1` i granice `Q1 − k·IQR`, `Q3 + k·IQR` (domyślnie `k=1.5`).
  Zwraca progi, liczby odstających i podgląd oznaczonych wierszy. Niczego nie usuwa.
  Braki nie są odstającymi; puste kolumny mają niewyznaczalne progi.
  Przy `IQR=0` odstające są wartości różne od wspólnego kwartyla.
- **Normalizuj (min–max)** przeskalowuje każdą wybraną cechę do zakresu `[0,1]`
  z dokładnością zmiennoprzecinkową. **Standaryzuj (z-score)** odejmuje średnią
  i dzieli przez odchylenie populacyjne (`ddof=0`, jak `StandardScaler`).
  Stałe kolumny otrzymują zera; braki pozostają brakami.

Nowe operacje traktują `+∞` i `−∞` w cechach numerycznych jak braki. Tabela braków
nadal liczy puste pola; nieskończoności są sygnalizowane osobno. Kolumny bool
i liczby zespolone nie są cechami ML. Transformacje eksploracyjne dopasowują
parametry do całej kopii roboczej — nie wolno używać takiej kopii do niezależnej
oceny regresji na zbiorze testowym.

### Regresja liniowa

Wybierz cel numeryczny, jedną lub kilka innych cech, udział części testowej,
imputację, skalowanie i `random_state`. Przycisk **Trenuj regresję** uruchamia
`LinearRegression` i pokazuje MAE, RMSE, R², współczynniki, wyraz wolny oraz
wartości rzeczywiste i przewidywane na części testowej z linią idealnej predykcji.

Regresja **zawsze otrzymuje oryginalne dane**, niezależnie od zmian w kopii roboczej:

1. Wiersze bez skończonego celu są pomijane; cel nigdy nie jest imputowany.
2. `train_test_split` losuje pozycje wierszy z zadanym `random_state` (domyślnie 42).
   W obu częściach muszą pozostać co najmniej dwie obserwacje.
3. `Pipeline(SimpleImputer → StandardScaler/MinMaxScaler/passthrough → LinearRegression)`
   dopasowuje imputer, skaler i model **wyłącznie na treningu**. Test jest tylko
   transformowany i oceniany. Trening z cechą całkowicie pustą w części treningowej
   kończy się komunikatem, nawet jeśli ma ona wartości w części testowej.

`MAE = mean(|y − ŷ|)`, `RMSE = sqrt(mean((y − ŷ)²))`,
`R² = 1 − sum((y − ŷ)²) / sum((y − mean(y))²)`. R² może być ujemne.
Dla stałego celu testowego R² jest wyświetlane jako **Nieokreślone**.
Współczynniki odnoszą się do cech **po wybranym skalowaniu**, cel pozostaje
w swoich jednostkach. Stałe i współliniowe cechy powodują ostrzeżenie o interpretacji.

To model liniowy z jednym losowym podziałem, bez walidacji krzyżowej, regularyzacji,
testów istotności i przedziałów predykcji. Małe próby dają niestabilną ocenę.
Dla szeregów czasowych, powtarzanych osób/grup i silnie zależnych obserwacji
potrzebny jest inny schemat podziału. Wielokrotne dobieranie parametrów na
podstawie tych samych metryk testowych również może prowadzić do optymistycznej oceny.

### K-Means

Wybierz numeryczne cechy **aktualnej kopii roboczej**, liczbę klastrów, imputację,
skalowanie i `random_state`. Algorytm dopasowuje imputer i skaler na całym
analizowanym zbiorze (analiza nienadzorowana), potem uruchamia scikit-learn `KMeans`:
`init="k-means++"`, `n_init=10`, `max_iter=300`, `tol=1e-4`, `algorithm="lloyd"`,
domyślnie `random_state=42`. Liczba klastrów nie może przekraczać liczby różnych
obserwacji po przygotowaniu cech; minimum to dwie obserwacje i jeden klaster.

- **Inertia** jest sumą kwadratów odległości od centrów w przestrzeni skalowanej.
  Maleje przy zwiększaniu liczby klastrów; sama nie wybiera właściwego `k`.
- **Silhouette score** ocenia separację w zakresie `[-1,1]`; wyższy wynik oznacza
  lepiej rozdzielone grupy. Wymaga od 2 do `n−1` reprezentowanych klastrów.
  Dla ponad 2000 wierszy używa deterministycznej losowej próby 2000 obserwacji,
  aby ograniczyć koszt obliczeń kwadratowych. Jeśli próba nie spełnia warunków
  metryki, wynik pozostaje **Nieokreślony**, z objaśnieniem.
- Wykres to rzut na dwie wybrane cechy skalowane, bez redukcji PCA. Dla jednej
  cechy druga oś oznacza pozycję wiersza. Tabele pokazują przypisania i centra
  w jednostkach kopii roboczej sprzed skalowania modelu.

K-Means preferuje zwarte, zbliżone do kulistych grupy, wymaga wyboru `k`, jest
wrażliwy na skalę, wartości odstające i inicjalizację; może znaleźć lokalne minimum.
Numery klastrów są umowne. Przy przyszłym porównaniu z R należy zachować kolejność
cech, imputację, `ddof=0` (R `scale()` zwykle używa `ddof=1`), parametry i tolerancję.
Ten sam seed nie zapewnia identycznej inicjalizacji w różnych bibliotekach ani
identycznych etykiet; należy porównywać podziały z uwzględnieniem permutacji etykiet
(np. ARI) i wartości funkcji celu. W tej wersji nie ma implementacji R.

### PCA — analiza głównych składowych

PCA (**Principal Component Analysis**) to nienadzorowana metoda liniowego
rzutowania cech na ortogonalne osie największej wariancji. **PC1** wyjaśnia
największą część zmienności danych po przygotowaniu; **PC2** wyjaśnia największą
część pozostałej zmienności w kierunku prostopadłym do PC1. Kolejne składowe
kontynuują ten proces. Nie ma tu zmiennej docelowej ani oceny jakości predykcji.

Obsługa w aplikacji:

1. Wczytaj własny CSV lub kliknij **Załaduj przykładowy zbiór**.
2. Otwórz **Zaawansowana analiza danych → PCA**. Wybierz **Kopię roboczą**
   (po transformacjach z zakładki czyszczenia) lub **Oryginalne dane (kopia)**.
3. Wskaż co najmniej dwie cechy numeryczne. Początkowo żadna nie jest wybrana:
   identyfikator, numer porządkowy czy kod kategorii zwykle nie jest wartościową
   cechą do PCA, nawet jeśli pandas rozpoznaje go jako liczbę.
4. Ustaw liczbę składowych, imputację średnią lub medianą oraz standaryzację
   albo normalizację min–max. Kliknij **Uruchom PCA**.
5. Odczytaj tabelę wariancji, scree plot (udział każdej składowej), wykres
   skumulowanej wariancji, tabelę wag i przekształcone dane. Wykres punktowy
   PC1–PC2 pojawia się tylko dla co najmniej dwóch wyznaczonych składowych.

Przygotowanie i walidacja:

- `src/dimensionality_reduction.py` udostępnia niezależną od Streamlit funkcję
  `run_pca(df, features, n_components=2, imputation="median", scaling="standard")`.
  `features` to jawna lista/tuple nazw kolumn; pozostałe parametry są nazwane.
- Kopia wybranych cech zamienia `±∞` na braki, a następnie dopasowany jest
  **Pipeline: SimpleImputer → StandardScaler/MinMaxScaler → PCA**.
  Nie usuwamy obserwacji ani nie modyfikujemy źródłowego DataFrame.
- `StandardScaler` stosuje odchylenie populacyjne (`ddof=0`), a `MinMaxScaler`
  skaluje każdą cechę do `[0,1]`. PCA następnie centruje przygotowane cechy.
  Imputacja i skalowanie są dopasowane na całej wybranej kopii, ponieważ to
  analiza eksploracyjna. Użycie PCA przed oceną modelu nadzorowanego wymaga
  ponownego dopasowania **całego pipeline tylko na treningu**.
- Wymagane są minimum dwie rzeczywiste cechy numeryczne i dwie obserwacje.
  Liczba składowych musi być całkowita w zakresie `1..min(n_obserwacji, n_cech)`.
  Kolumny bool, tekstowe i zespolone nie są dopuszczane. Cecha bez żadnej
  skończonej wartości powoduje komunikat, zamiast automatycznego usunięcia.
- Stałe cechy pozostają w analizie z ostrzeżeniem i nie wnoszą wariancji.
  Zerowa całkowita wariancja uniemożliwia PCA. Niewyznaczalne wyniki lub zakresy
  liczb powodujące przepełnienie są zgłaszane jako `AnalysisError`.
- Algorytm to `sklearn.decomposition.PCA(svd_solver="full", whiten=False)`:
  pełny, deterministyczny SVD bez losowania. Zmiana pliku, kopii danych,
  zastosowanie transformacji, reset lub zmiana parametrów unieważniają wynik;
  poprzedni wynik nie wraca po ponownym wybraniu dawnych parametrów.

Interpretacja wyników:

- **Wyjaśniona wariancja** to wariancja wyników składowej z dzielnikiem `n−1`.
  **Udział wyjaśnionej wariancji** dzieli ją przez całkowitą wariancję wszystkich
  przygotowanych cech. Suma udziałów przy wyborze tylko części składowych może
  być mniejsza niż 100%; nie przeskalowujemy jej sztucznie do 100%.
- **Skumulowana wariancja** sumuje udziały od PC1 do danej składowej i pokazuje,
  jaką część wariancji zachowuje redukcja. Tabela i wykresy w UI pokazują procenty;
  w wyniku API proporcje są zapisane jako liczby od 0 do 1 (z dokładnością float).
- **Współczynniki składowych** (`components_`) definiują kierunki osi: wiersz
  oznacza składową, kolumna cechę po imputacji i skalowaniu. Dla przygotowanej
  obserwacji `z`: `PCk = suma_j(w[k,j] * (z[j] − średnia_PCA[j]))`.
  To podpisane wagi wektorów jednostkowych, **nie procenty udziału, korelacje
  ani miary przyczynowej ważności**. Stała cecha może mieć wagę na osi zerowej
  wariancji, ale nie wnosi do wyników zmienności.
- Przekształcone dane (`scores`) mają po jednym wierszu na obserwację i kolumny
  PC1, PC2, itd.; zachowują indeks wejściowy, również powtórzony.

Ograniczenia: redukcja zwykle powoduje utratę informacji, a duża zachowana
wariancja nie gwarantuje przydatności dla klasyfikacji, klasteryzacji czy regresji.
PCA jest liniowe, wrażliwe na odstające, dobór cech, skalowanie oraz sposób
uzupełniania braków. Znak osi jest umowny: odwrócenie wag i wyników składowej
nie zmienia wariancji ani geometrii. Przy równych wartościach własnych kierunki
w odpowiadającej im podprzestrzeni również nie są jednoznaczne. Rząd danych
po centrowaniu nie przekracza `n_obserwacji−1`; niektóre dopuszczalne składowe
mogą mieć zerową lub numerycznie znikomą wariancję. Pełny SVD może być kosztowny
dla bardzo szerokich zbiorów, a wykres dwóch osi nie pokazuje pozostałych wymiarów.

Przykład dla syntetycznych studentów: wybierz `wiek`, `godziny_nauki`,
`frekwencja`, `wynik_egzaminu`, dwie składowe, medianę i standaryzację.
PC1 wyjaśnia około **75,04%**, PC2 **22,40%**, razem **97,44%** wariancji;
tabela wynikowa ma 20 wierszy i dwie kolumny. Te wartości opisują tę konkretną
kopię i ustawienia. Zmień liczbę składowych na 1, aby zobaczyć brak wykresu 2D,
lub na 4, aby zachować pełną wariancję (z dokładnością numeryczną).

```python
from src.data_loader import load_csv
from src.dimensionality_reduction import run_pca

data = load_csv("data/sample_students.csv")
result = run_pca(
    data, ["wiek", "godziny_nauki", "frekwencja", "wynik_egzaminu"],
    n_components=2, imputation="median", scaling="standard",
)
print(result.variance)
print(result.components)
print(result.scores.head())
```

`PCAResult` udostępnia dopasowany `pipeline`, `scores`, `components`, `variance`
i `constant_features`. Pozwala to w przyszłości wywoływać PCA z modułu LLM,
porównywać K-Means na cechach pierwotnych i składowych oraz odtworzyć analizę w R.
Przy nowych obserwacjach należy wybrać te same cechy w tej samej kolejności i
zamienić nieskończoności na braki przez istniejące `numeric_selection` przed
`result.pipeline.transform(...)`. Do porównań z R trzeba uzgodnić imputację,
skalowanie (`ddof=0`), centrowanie, wybielanie, liczbę składowych i tolerancję;
porównywać wariancję oraz osie z uwzględnieniem umownych znaków i degeneracji.
Ten etap nie dodaje automatycznego porównania K-Means ani integracji R/LLM.

### Wywołania poza interfejsem

Funkcje nie zależą od Streamlit i nie modyfikują argumentów. Wyniki modeli
zawierają pipeline i ramki/serie pandas; regresja udostępnia także pozycje train/test,
jednoznaczne również przy powtórzonym indeksie. Błędne dane i parametry zgłaszają
`AnalysisError`. Przykład uruchamiany z katalogu repozytorium:

```python
from src.data_loader import load_csv
from src.data_preparation import impute_missing
from src.ml_models import train_linear_regression, train_kmeans

original = load_csv("data/sample_students.csv")
working = impute_missing(original, ["wiek", "godziny_nauki"], strategy="median")
regression = train_linear_regression(
    original, "wynik_egzaminu", ["godziny_nauki", "frekwencja"], random_state=42,
)
clusters = train_kmeans(working, ["wiek", "godziny_nauki"], n_clusters=3, random_state=42)
print(regression.metrics)
print(clusters.inertia, clusters.silhouette)
```

API stanowi podstawę przyszłych adapterów LLM i porównań z R, ale nie dodaje
żadnej z tych integracji.

## Interpretacja i ograniczenia MVP

Analizy obejmują cały zbiór, niezależnie od liczby wierszy w podglądzie.
W dotychczasowych zakładkach MVP braki są pomijane, bez imputacji. Puste pola, same białe znaki i standardowe
znaczniki pandas (np. `NA`, `NaN`, `NULL`) są traktowane jako braki.
Liczby rozpoznaje pandas; kolumny mieszane z tekstem pozostają nienumeryczne.
Identyfikatory zapisane wyłącznie cyframi mogą zostać uznane za liczby;
przy wyborze kolumn do analizy należy uwzględnić ich znaczenie.

Wartości nieskończone są pomijane w analizach i wykresach. Tabela braków
opisuje dane oryginalne i nie zalicza nieskończoności do pustych pól.
Odchylenie standardowe wymaga dwóch skończonych obserwacji. Korelacja pomija
kolumny stałe lub z mniej niż dwiema różnymi wartościami, a dla par wymaga
co najmniej dwóch wspólnych obserwacji. Wyniki niewyznaczalne mają `NaN`.
Korelacja z dwóch punktów ma małą wartość interpretacyjną; korelacja nie oznacza
przyczynowości. Kolumny logiczne nie są analizowane jak liczby.

Automatyczne rozpoznanie separatora opiera się na nagłówku, a kodowania są
próbowane w kolejności UTF-8, CP1250, CP1252. Kodowania jednobajtowe mogą być
niejednoznaczne. Jeśli tekst wygląda niepoprawnie, wskaż kodowanie ręcznie.
Nie każdy plik tekstowy da się odróżnić od jednokolumnowego CSV.
Nie obsługujemy XLSX, archiwów, UTF-16, automatycznej konwersji dat ani ręcznej edycji komórek.
Wykres słupkowy ma limit 50 kategorii; początkowy wybór macierzy obejmuje
do 10 kolumn. Współczynniki i pełne wykresy dużych zbiorów mogą obciążać pamięć;
limit bajtów CSV nie jest limitem pamięci po wczytaniu. Plotly dobiera granice
histogramu, więc zadana liczba przedziałów jest orientacyjna.

## Struktura

```text
ai-data-analyst/
├── app.py
├── src/
│   ├── __init__.py
│   ├── data_loader.py
│   ├── data_analysis.py
│   ├── analysis_validation.py
│   ├── data_preparation.py
│   ├── ml_models.py
│   ├── dimensionality_reduction.py
│   ├── bike_sharing_data.py
│   ├── bike_sharing_study.py
│   ├── bike_sharing_ui.py
│   ├── advanced_ui.py
│   ├── visualizations.py
│   ├── theme.py
│   ├── llm_client.py
│   ├── prompting.py
│   ├── assistant.py
│   ├── code_validation.py
│   ├── code_execution.py
│   ├── sandbox_runner.py
│   ├── evaluation.py
│   └── assistant_ui.py
├── tests/
│   ├── test_data_loader.py
│   ├── test_data_analysis.py
│   ├── test_visualizations.py
│   ├── test_data_preparation.py
│   ├── test_ml_models.py
│   ├── test_advanced_app.py
│   ├── test_dimensionality_reduction.py
│   ├── test_pca_visualizations.py
│   ├── test_pca_app.py
│   ├── test_bike_sharing_data.py
│   ├── test_bike_sharing_study.py
│   ├── test_bike_sharing_app.py
│   ├── test_code_validation.py
│   ├── test_code_execution.py
│   ├── test_assistant.py
│   ├── test_evaluation.py
│   ├── test_assistant_app.py
│   ├── conftest.py
│   └── test_app.py
├── prompts/
│   ├── README.md
│   ├── system_minimal.md
│   ├── system_base.md
│   ├── user_question.md
│   ├── few_shot_examples.md
│   ├── plan.md
│   ├── code_from_plan.md
│   ├── repair.md
│   ├── review.md
│   ├── archive/ (wcześniejsze wersje promptów)
│   ├── interpret.md
│   └── interpret_user.md
├── data/
│   ├── sample_students.csv
│   ├── eval/
│   │   ├── README.md
│   │   └── prompt_injection.csv
│   └── bike_sharing/
│       ├── SOURCE.md
│       ├── hour.csv
│       ├── Readme_UCI.txt
│       └── manifest.json
├── experiments/
│   ├── bike_sharing/
│   │   ├── run.py
│   │   ├── artifacts.py
│   │   ├── config.json
│   │   ├── METHODOLOGY.md
│   │   ├── REPORT.md
│   │   └── README.md
│   └── prompt_eval/
│       ├── run.py
│       ├── testset.json
│       ├── README.md
│       ├── RESULTS.md
│       └── results/
├── .streamlit/
│   └── config.toml
├── .gitattributes
├── .gitignore
├── pytest.ini
├── requirements.txt
└── README.md
```

## Testy i sprawdzenie serwera

```bash
python -m pytest -q
python -m pytest -q -W error
python -m streamlit run app.py --server.headless true
```

Przy działającym serwerze, w drugim terminalu:

```bash
curl --fail http://localhost:8501/_stcore/health
```

Oczekiwany wynik kontroli zdrowia: `ok`. Testy obejmują separatory, polskie
kodowania, braki, błędne pliki, limit rozmiaru, statystyki na znanych danych,
korelacje, przypadki niewyznaczalne, dane tekstowe, obiekty i wartości wykresów
oraz działanie przykładu i przełączanie wykresów w Streamlit AppTest.
AppTest sprawdza logikę interfejsu; nie zastępuje oceny wyglądu w przeglądarce.

Badanie Bike Sharing zostało wykonane na oficjalnym hour.csv i zapisane w
`experiments/bike_sharing/results/`. Pełny test rzeczywistego zbioru jest
wykonywany; nie jest już pomijany z powodu wcześniejszej blokady sieciowej.
Testy obejmują także powtórzenie pełnego badania w Streamlit i porównanie
metryk aplikacji z zapisanymi wynikami. Szczegóły aktualnej weryfikacji
znajdują się w instrukcji eksperymentu.
Aktualny wynik pełnego zestawu: **340 passed**, zero pominięć i błędów
(`python -m pytest -q -W error`, 9.12.2026), w tym 52 testy warstwy asystenta:
walidacja i wykonanie kodu, techniki promptowania na kliencie testowym, ocena
odpowiedzi oraz zakładka czatu w AppTest. Testy nie wywołują API OpenAI. Dwa uruchomienia rzeczywistego eksperymentu
dały identyczne metadane i SHA-256 wszystkich 77 artefaktów. Serwer Streamlit
zwrócił HTTP 200 i `ok` kontroli zdrowia; `pip check` nie wykazał konfliktów.

Testy rozszerzenia sprawdzają również: niezmienność oryginału, imputację,
usuwanie wierszy, IQR, oba skalowania, znane współczynniki i metryki regresji,
brak wpływu zmiany części testowej na dopasowane transformatory i model,
znane klastry, powtarzalność, brakujące cele, puste/stałe cechy, powtórzone indeksy,
niewyznaczalne metryki, błędne parametry oraz operacje, trening i reset danych w AppTest.

Weryfikacja etapu PCA (28.10.2026): `python -m pytest -q -W error` —
**238 zaliczonych testów** (166 dotychczasowych i 72 nowe), zero błędów i testów
pominiętych. Testy PCA obejmują znane kierunki i wartości własne, zgodność
projekcji z wagami, wariancję częściową i pełną, imputację, skalowanie, dane
stałe/puste/nieskończone, błędne parametry, powtarzalność, niezmienność oryginału,
wartości na wykresach oraz unieważnianie wyników i wariant jednej składowej w AppTest.
Na syntetycznych cechach `x` i `2*x` PC1 wyjaśnia 100% wariancji (z dokładnością
numeryczną); na studentach dwie składowe wyjaśniają 97,44%, cztery — 100%.
Serwer `app.py` zwrócił HTTP 200 dla HTML i `ok` dla `/_stcore/health`, po czym
został zatrzymany. `pip check` i `git diff --check` zakończyły się poprawnie.
PCA korzysta z już wymaganej biblioteki scikit-learn; nie dodano zależności.

Weryfikacja etapu Advanced Data Analysis (28.10.2026, Python 3.12.14, pandas 2.3.3,
NumPy 2.5.4, scikit-learn 1.9.1, Streamlit 1.66.0, Plotly 6.9.0):
`python -m pytest -q -W error` — **166 zaliczonych testów** (51 poprzednich
i 115 nowych), bez testów pominiętych. `pip check` nie wykazał konfliktów.
Rzeczywisty serwer `app.py` zwrócił HTTP 200 dla strony głównej i `ok` dla
`/_stcore/health`; proces testowy został następnie zatrzymany.
Przykład API powyżej: MAE 3,71895, RMSE 6,38476, R² 0,77026;
K-Means: inertia 13,55362 i silhouette 0,41429.

Weryfikacja MVP (21.10.2026, Python 3.12.14): `python -m pytest -q -W error`
— **51 testów przeszło, bez ostrzeżeń**. `pip check` nie wykazał konfliktów.
Serwer uruchomił się na porcie 8501, a `/_stcore/health` zwrócił `ok`.
Dla przykładu potwierdzono średnią wyniku egzaminu 70,0526 i korelację
godzin nauki z wynikiem 0,990793 oraz wygenerowanie czterech typów wykresów.

## Prywatność i bezpieczeństwo

Dane użytkownika są przetwarzane w pamięci procesu serwera Streamlit i nie są
zapisywane trwale; na czas wykonania kodu asystenta kopia zbioru trafia do
katalogu tymczasowego, który jest usuwany po zakończeniu procesu.
Przy uruchomieniu w chmurze przeglądarka przesyła plik do tego serwera.
Klasyczne zakładki niczego nie wysyłają na zewnątrz. Zakładka Asystent AI wysyła
do OpenAI wyłącznie pytanie, opis zbioru i skrót wyniku, po zaznaczeniu zgody
(szczegóły w sekcji „Dane wysyłane do OpenAI”).
Nie ma współdzielonego cache danych użytkownika. Telemetria Streamlit jest
wyłączona w `.streamlit/config.toml`. Klucz API jest czytany ze zmiennej
środowiskowej, z lokalnych sekretów Streamlit albo z pola w interfejsie
(pamięć sesji); nie jest zapisywany ani przekazywany do procesu wykonującego kod.
`.gitignore` wyklucza m.in. `.venv`, `.env` i `.streamlit/secrets.toml`.
Zbiory przykładowe i testowe są syntetyczne albo publiczne (UCI, CC BY 4.0)
i nie zawierają danych osobowych.

## Wykorzystanie AI w projekcie

Kod warstwy asystenta, prompty, zbiór testowy, testy i dokumentacja powstały
z pomocą narzędzia Claude Code (Anthropic) na podstawie poleceń autora, który
odpowiada za ich weryfikację. Kod i interpretacje pokazywane w aplikacji oraz
zapisane w `experiments/prompt_eval/results/` generuje model OpenAI. Test końcowy
(zbiór kontrolny, ataki, powtórzenia, ablację) przeprowadził Claude Code; oceny
interpretacji w `results/judge_final/` wystawił model `gpt-4.1` jako sędzia, a
ich ręczną weryfikację (`manual_review.md`) przygotował Claude Code, nie człowiek.
