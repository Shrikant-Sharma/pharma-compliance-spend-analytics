# Matching people by name, measured against the NPI

8,000 payment recipients were matched by name and state to 276,655 prescribers. 5,319 of them really are in the prescriber file, by NPI.

| Rule | Matches made | Right | Wrong | Precision | Recall | Tied, left unmatched |
|---|---|---|---|---|---|---|
| Exact cleaned name and state, one candidate only | 4,884 | 4,841 | 43 | 99.1% | 91.0% | |
| Similarity at least 1.00 | 4,956 | 4,912 | 44 | 99.1% | 92.3% | 20 |
| Similarity at least 0.98 | 4,989 | 4,930 | 59 | 98.8% | 92.7% | 21 |
| Similarity at least 0.96 (chosen) | 5,033 | 4,954 | 79 | 98.4% | 93.1% | 21 |
| Similarity at least 0.94 | 5,099 | 4,993 | 106 | 97.9% | 93.9% | 22 |
| Similarity at least 0.92 | 5,163 | 5,006 | 157 | 97.0% | 94.1% | 27 |
| Similarity at least 0.90 | 5,280 | 5,010 | 270 | 94.9% | 94.2% | 32 |
| Similarity at least 0.88 | 5,472 | 5,013 | 459 | 91.6% | 94.2% | 41 |
| Similarity at least 0.85 | 5,837 | 5,014 | 823 | 85.9% | 94.3% | 57 |

Pairs the fuzzy rule found and exact matching missed (payment file / prescriber file, similarity): OSBORNE, LA DONNA / OSBORNE, LADONNA (0.99); VAN RIESSEN, JAMES / VANRIESSEN, JAMES (0.99); VALURE, ELIZABETH / VALURE, ELIZABETH ANN (0.98); MANIAR, MIHER / MANIAR, MIHIR (0.96); WALLACE, MELAINE / WALLACE, MELANIE (0.99); ATTIA, NADAR / ATTIA, NADER (0.96).

Pairs it got wrong: WILKES, ANDREW / WILKS, ANDREW (0.98); PATEL, EKTABEN / PATEL, EKTA (0.97); SINGH, SUNDEEP / SINGH, SANDEEP (0.97); HILL, LINDA / HILL, LINDSAY (0.98); JACKSON, ALLISON / JACKSON, ALISON (0.98); PATEL, PRITESH / PATEL, PRIYESH (0.97).
