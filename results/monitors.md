# Data-quality monitors

| Monitor | Value | Limit | Result | On failure | Owner |
|---|---|---|---|---|---|
| Rows read from the full Open Payments file | 15,498,687 | at least 14,000,000 | pass | stop | Pipeline owner |
| Share of the class's payment rows with no NPI | 0.1% | at most 1.0% | pass | warn | Pipeline owner |
| Change in the class's prescribing rows from last year | 5.6% | at least -15.0%, at most 15.0% | pass | stop | Pipeline owner |
| Rows that repeat a prescriber and drug within a year | 0 | at most 0 | pass | stop | Pipeline owner |
| Prescribing rows whose NPI is not ten digits | 0 | at most 0 | pass | stop | Pipeline owner |
| Prescribing rows with 10 or fewer claims, which the file should never hold | 0 | at most 0 | pass | stop | Pipeline owner |
| Share of prescribing rows whose patient count is hidden | 54.6% | at most 60.0% | pass | warn | Pipeline owner |
| Brand names in the class's rows that settings.json does not list | 1 | at most 1 | pass | warn | Brand analytics lead |
| Change in the class's claims from last year | 10.8% | at least 0.0%, at most 20.0% | pass | warn | Brand analytics lead |
| Change in the brand's claims from last year | -0.1% | at least -5.0%, at most 5.0% | pass | warn | Brand analytics lead |
| Share of the brand's paid recipients found among the class's prescribers | 59.0% | at least 50.0% | pass | warn | Data steward (people and matching) |
| Share of this project's physicians found among the class's prescribers | 23.8% | at least 20.0% | pass | warn | Data steward (people and matching) |
| For people in both files, share whose cleaned last name is the same | 97.7% | at least 95.0% | pass | warn | Data steward (people and matching) |
| For people in both files, share whose state is the same | 98.6% | at least 90.0% | pass | warn | Data steward (people and matching) |
| For people in both files with a specialty that can be compared, share whose specialty group is the same | 96.8% | at least 85.0% | pass | warn | Data steward (people and matching) |
