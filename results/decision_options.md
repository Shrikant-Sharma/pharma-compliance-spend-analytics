# The options for decisions 1 and 2, on this run's data

## Decision 1: the target rule

276,655 prescribers of the class in 2024. The brand's share of all their class claims: 20.0%.

| Rule | Prescribers | Of all | Of class claims | Their brand share | No brand row | Median class claims |
|---|---|---|---|---|---|---|
| 50th percentile (45 claims), share at most 15% | 40,414 | 14.6% | 28.7% | 8.6% | 19,275 | 121 |
| 50th percentile (45 claims), share at most 20% | 70,380 | 25.4% | 47.7% | 11.5% | 29,284 | 111 |
| 50th percentile (45 claims), share at most 25% | 89,794 | 32.5% | 61.8% | 14.0% | 29,284 | 113 |
| 75th percentile (108 claims), share at most 15% | 22,741 | 8.2% | 24.0% | 9.8% | 4,313 | 204 |
| 75th percentile (108 claims), share at most 20% (in settings.json now) | 36,105 | 13.1% | 39.5% | 12.8% | 4,313 | 210 |
| 75th percentile (108 claims), share at most 25% | 47,214 | 17.1% | 51.5% | 15.0% | 4,313 | 211 |
| 90th percentile (245 claims), share at most 15% | 9,051 | 3.3% | 16.6% | 10.5% | 342 | 403 |
| 90th percentile (245 claims), share at most 20% | 15,091 | 5.5% | 28.1% | 13.3% | 342 | 414 |
| 90th percentile (245 claims), share at most 25% | 19,837 | 7.2% | 36.7% | 15.4% | 342 | 414 |

## Decision 2: the name-match cut-off

8,000 recipients, 5,319 of them truly in the prescriber file.

| Rule | Matches made | Right | Wrong | Precision | Recall |
|---|---|---|---|---|---|
| Exact cleaned name and state | 4,884 | 4,841 | 43 | 99.1% | 91.0% |
| Similarity at least 1.00 | 4,956 | 4,912 | 44 | 99.1% | 92.3% |
| Similarity at least 0.98 | 4,989 | 4,930 | 59 | 98.8% | 92.7% |
| Similarity at least 0.96 | 5,033 | 4,954 | 79 | 98.4% | 93.1% |
| Similarity at least 0.94 | 5,099 | 4,993 | 106 | 97.9% | 93.9% |
| Similarity at least 0.92 | 5,163 | 5,006 | 157 | 97.0% | 94.1% |
| Similarity at least 0.90 | 5,280 | 5,010 | 270 | 94.9% | 94.2% |
| Similarity at least 0.88 | 5,472 | 5,013 | 459 | 91.6% | 94.2% |
| Similarity at least 0.85 | 5,837 | 5,014 | 823 | 85.9% | 94.3% |
