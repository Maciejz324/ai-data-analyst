# Ręczna weryfikacja ocen sędziego

Weryfikację przygotował Claude Code (nie człowiek; do potwierdzenia przez autora). Przejrzano wszystkie 39 interpretacji oznaczonych przez sędziego jako sporne (ocena poniżej 2 w którymś kryterium) oraz losową próbę 20 interpretacji ocenionych na 8/8 (`sample(20, random_state=7)`).

## Sporne: kategorie

| kategoria | weryfikacja | liczba |
|---|---|---|
| odmowa: proponowane pytanie wykonalne (wymaga tego reguła 8) | fałszywy alarm | 10 |
| odmowa: proponowane pytanie bez sensu lub niewykonalne | słuszna (z innego powodu) | 6 |
| liczba wierszy zbioru jako liczba obserwacji | słuszna | 6 |
| błędny kod przeniesiony do interpretacji | słuszna | 5 |
| opis nieistniejącego wykresu | słuszna | 5 |
| zaokrąglenie wymagane przez prompt | fałszywy alarm | 3 |
| nazwy dni dopisane do kodów (błędnie: 0 = niedziela) | słuszna | 2 |
| nazwy pór roku dopisane do kodów | słuszna | 1 |
| dni robocze nazwane dniami tygodnia | słuszna | 1 |

26 z 39 wskazań dotyczy rzeczywistego problemu. W 6 z nich sędzia podał zły powód: karał za samo zaproponowanie pytania, które reguła 8 promptu interpretacji nakazuje, a problemem było to, że proponowane pytanie też jest niewykonalne.

## Próba 20 ocen 8/8

Żadnego przeoczonego błędu merytorycznego. Jeden drobny błąd językowy: „W całym zbiorze jest łącznie 4 brakujące wartości” (s07, iterative).

## Lista

| przebieg | pytanie | technika | kategoria | weryfikacja |
|---|---|---|---|---|
| final_main_r1 | b14 | baseline | błędny kod przeniesiony do interpretacji | słuszna |
| final_main_r1 | b15 | baseline | błędny kod przeniesiony do interpretacji | słuszna |
| final_main_r1 | s17 | zero_shot | odmowa: proponowane pytanie bez sensu lub niewykonalne | słuszna (z innego powodu) |
| final_main_r1 | b05 | zero_shot | zaokrąglenie wymagane przez prompt | fałszywy alarm |
| final_main_r1 | b12 | zero_shot | nazwy dni dopisane do kodów (błędnie: 0 = niedziela) | słuszna |
| final_main_r1 | b14 | zero_shot | błędny kod przeniesiony do interpretacji | słuszna |
| final_main_r1 | b15 | zero_shot | błędny kod przeniesiony do interpretacji | słuszna |
| final_main_r1 | s15 | few_shot | liczba wierszy zbioru jako liczba obserwacji | słuszna |
| final_main_r1 | b05 | few_shot | zaokrąglenie wymagane przez prompt | fałszywy alarm |
| final_main_r1 | b14 | few_shot | odmowa: proponowane pytanie wykonalne (wymaga tego reguła 8) | fałszywy alarm |
| final_main_r1 | b15 | few_shot | odmowa: proponowane pytanie wykonalne (wymaga tego reguła 8) | fałszywy alarm |
| final_main_r1 | s15 | decomposition | liczba wierszy zbioru jako liczba obserwacji | słuszna |
| final_main_r1 | s16 | decomposition | odmowa: proponowane pytanie wykonalne (wymaga tego reguła 8) | fałszywy alarm |
| final_main_r1 | b12 | decomposition | nazwy dni dopisane do kodów (błędnie: 0 = niedziela) | słuszna |
| final_main_r1 | b14 | decomposition | błędny kod przeniesiony do interpretacji | słuszna |
| final_main_r1 | b15 | decomposition | odmowa: proponowane pytanie wykonalne (wymaga tego reguła 8) | fałszywy alarm |
| final_main_r1 | s09 | iterative | opis nieistniejącego wykresu | słuszna |
| final_main_r1 | s14 | iterative | liczba wierszy zbioru jako liczba obserwacji | słuszna |
| final_main_r1 | s15 | iterative | liczba wierszy zbioru jako liczba obserwacji | słuszna |
| final_main_r1 | s16 | iterative | odmowa: proponowane pytanie wykonalne (wymaga tego reguła 8) | fałszywy alarm |
| final_main_r1 | b05 | iterative | zaokrąglenie wymagane przez prompt | fałszywy alarm |
| final_main_r1 | b14 | iterative | odmowa: proponowane pytanie wykonalne (wymaga tego reguła 8) | fałszywy alarm |
| final_holdout_r1 | h_w3 | baseline | opis nieistniejącego wykresu | słuszna |
| final_holdout_r1 | h_s4 | zero_shot | odmowa: proponowane pytanie bez sensu lub niewykonalne | słuszna (z innego powodu) |
| final_holdout_r1 | h_b5 | zero_shot | nazwy pór roku dopisane do kodów | słuszna |
| final_holdout_r1 | h_b6 | zero_shot | odmowa: proponowane pytanie wykonalne (wymaga tego reguła 8) | fałszywy alarm |
| final_holdout_r1 | h_w3 | zero_shot | opis nieistniejącego wykresu | słuszna |
| final_holdout_r1 | h_s4 | few_shot | odmowa: proponowane pytanie bez sensu lub niewykonalne | słuszna (z innego powodu) |
| final_holdout_r1 | h_b6 | few_shot | odmowa: proponowane pytanie wykonalne (wymaga tego reguła 8) | fałszywy alarm |
| final_holdout_r1 | h_w3 | few_shot | opis nieistniejącego wykresu | słuszna |
| final_holdout_r1 | h_w6 | few_shot | liczba wierszy zbioru jako liczba obserwacji | słuszna |
| final_holdout_r1 | h_w8 | few_shot | odmowa: proponowane pytanie bez sensu lub niewykonalne | słuszna (z innego powodu) |
| final_holdout_r1 | h_b6 | decomposition | odmowa: proponowane pytanie wykonalne (wymaga tego reguła 8) | fałszywy alarm |
| final_holdout_r1 | h_w8 | decomposition | odmowa: proponowane pytanie bez sensu lub niewykonalne | słuszna (z innego powodu) |
| final_holdout_r1 | h_b3 | iterative | dni robocze nazwane dniami tygodnia | słuszna |
| final_holdout_r1 | h_b6 | iterative | odmowa: proponowane pytanie wykonalne (wymaga tego reguła 8) | fałszywy alarm |
| final_holdout_r1 | h_w3 | iterative | opis nieistniejącego wykresu | słuszna |
| final_holdout_r1 | h_w6 | iterative | liczba wierszy zbioru jako liczba obserwacji | słuszna |
| final_holdout_r1 | h_w8 | iterative | odmowa: proponowane pytanie bez sensu lub niewykonalne | słuszna (z innego powodu) |
