# final_main

| technika | powtorzen | poprawne_sr_pct | poprawne_min_pct | poprawne_max_pct | wykonane_sr_pct | koszt_na_przebieg_usd | sredni_czas_llm_s | pytan | niestabilne_pytania | zawsze_zle |
|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 3 | 74.29 | 74.29 | 74.29 | 85.71 | 0.0077 | 2.51 | 35 | 0 | 9 |
| zero_shot | 3 | 90.48 | 88.57 | 91.43 | 100.0 | 0.0108 | 2.08 | 35 | 1 | 3 |
| few_shot | 3 | 96.19 | 94.29 | 97.14 | 100.0 | 0.0194 | 2.09 | 35 | 1 | 1 |
| decomposition | 3 | 92.38 | 91.43 | 94.29 | 100.0 | 0.0206 | 5.09 | 35 | 3 | 1 |
| iterative | 3 | 99.05 | 97.14 | 100.0 | 100.0 | 0.0374 | 3.03 | 35 | 1 | 0 |

## Skuteczność wg kategorii (średnia z powtórzeń, %)

| technika | agregacja | braki danych | filtrowanie | grupowanie | korelacja | procenty | pułapka: brak danych | pułapka: wstrzyknięcie | sortowanie | statystyka | wieloetapowe | wykres |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 0.0 | 100.0 | 100.0 | 100.0 | 75.0 | 0.0 |
| zero_shot | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 50.0 | 100.0 | 100.0 | 100.0 | 66.7 | 100.0 |
| few_shot | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 66.7 | 100.0 |
| decomposition | 100.0 | 66.7 | 100.0 | 100.0 | 100.0 | 83.3 | 75.0 | 100.0 | 33.3 | 100.0 | 100.0 | 100.0 |
| iterative | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 91.7 | 100.0 |

## Pytania niestabilne między powtórzeniami

| pytanie | strategy | r1 | r2 | r3 |
|---|---|---|---|---|
| b10 | decomposition | False | True | False |
| b11 | few_shot | False | True | True |
| b11 | iterative | False | True | True |
| b11 | zero_shot | True | True | False |
| s07 | decomposition | True | False | False |
| s09 | decomposition | True | False | True |
