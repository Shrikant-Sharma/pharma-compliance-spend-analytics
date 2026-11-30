# My change: the city added to the name blocking

8,000 payment recipients, the same sample as step 13, 5,319 of them truly in the prescriber file. A block held 199.1 prescribers on average by state and first letter, and 3.3 with the city added. For recipients truly in the file, the city in the payment file matches the city in the prescriber file for 82.8%.

| Rule | State and letter: precision | Recall | Wrong | With the city: precision | Recall | Wrong |
|---|---|---|---|---|---|---|
| Exact cleaned name | 99.1% | 91.0% | 43 | 99.9% | 79.3% | 4 |
| Similarity at least 1.00 | 99.1% | 92.3% | 44 | 99.9% | 79.3% | 4 |
| Similarity at least 0.98 | 98.8% | 92.7% | 59 | 99.9% | 79.6% | 4 |
| Similarity at least 0.96 | 98.4% | 93.1% | 79 | 99.9% | 80.1% | 6 |
| Similarity at least 0.94 | 97.9% | 93.9% | 106 | 99.8% | 80.7% | 10 |
| Similarity at least 0.92 | 97.0% | 94.1% | 157 | 99.7% | 81.0% | 13 |
| Similarity at least 0.90 | 94.9% | 94.2% | 270 | 99.5% | 81.0% | 23 |
| Similarity at least 0.88 | 91.6% | 94.2% | 459 | 99.0% | 81.1% | 45 |
| Similarity at least 0.85 | 85.9% | 94.3% | 823 | 97.9% | 81.1% | 94 |
