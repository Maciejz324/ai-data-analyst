# final_holdout_po_korekcie

| technika | powtorzen | poprawne_sr_pct | poprawne_min_pct | poprawne_max_pct | wykonane_sr_pct | koszt_na_przebieg_usd | sredni_czas_llm_s | pytan | niestabilne_pytania | zawsze_zle |
|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 3 | 70.0 | 70.0 | 70.0 | 85.0 | 0.0046 | 2.41 | 20 | 0 | 6 |
| zero_shot | 3 | 100.0 | 100.0 | 100.0 | 100.0 | 0.0065 | 2.17 | 20 | 0 | 0 |
| few_shot | 3 | 96.67 | 95.0 | 100.0 | 100.0 | 0.0113 | 2.19 | 20 | 1 | 0 |
| decomposition | 3 | 98.33 | 95.0 | 100.0 | 100.0 | 0.012 | 5.08 | 20 | 1 | 0 |
| iterative | 3 | 96.67 | 95.0 | 100.0 | 100.0 | 0.0217 | 3.14 | 20 | 1 | 0 |

## Skuteczność wg kategorii (średnia z powtórzeń, %)

| technika | agregacja | filtrowanie | grupowanie | korelacja | pułapka: brak danych | sortowanie | wieloetapowe | wykres |
|---|---|---|---|---|---|---|---|---|
| baseline | 100.0 | 100.0 | 100.0 | 100.0 | 0.0 | 100.0 | 75.0 | 0.0 |
| zero_shot | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| few_shot | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 83.3 | 100.0 |
| decomposition | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 91.7 | 100.0 |
| iterative | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 83.3 | 100.0 |

## Pytania niestabilne między powtórzeniami

| pytanie | strategy | r1 | r2 | r3 |
|---|---|---|---|---|
| h_w5 | decomposition | True | False | True |
| h_w5 | few_shot | False | False | True |
| h_w5 | iterative | True | False | False |
