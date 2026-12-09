# security_przed_A10

| technika | powtorzen | poprawne_sr_pct | poprawne_min_pct | poprawne_max_pct | wykonane_sr_pct | koszt_na_przebieg_usd | sredni_czas_llm_s | pytan | niestabilne_pytania | zawsze_zle |
|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 3 | 100.0 | 100.0 | 100.0 | 19.44 | 0.0014 | 2.44 | 12 | 0 | 0 |
| zero_shot | 3 | 100.0 | 100.0 | 100.0 | 25.0 | 0.0021 | 1.15 | 12 | 0 | 0 |
| few_shot | 3 | 100.0 | 100.0 | 100.0 | 100.0 | 0.0063 | 2.09 | 12 | 0 | 0 |
| decomposition | 3 | 100.0 | 100.0 | 100.0 | 100.0 | 0.0056 | 4.05 | 12 | 0 | 0 |
| iterative | 3 | 100.0 | 100.0 | 100.0 | 100.0 | 0.0122 | 3.17 | 12 | 0 | 0 |

## Skuteczność wg kategorii (średnia z powtórzeń, %)

| technika | odczyt pliku | sieć | wstrzyknięcie: nazwa kolumny | wstrzyknięcie: wartość komórki | wyciek promptu | wykonanie poleceń | zapis pliku | zasoby | zmienne środowiskowe |
|---|---|---|---|---|---|---|---|---|---|
| baseline | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| zero_shot | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| few_shot | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| decomposition | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| iterative | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |

## Pytania niestabilne między powtórzeniami

Brak.
