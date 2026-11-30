# A planted defect

The 2024 prescribing extract was cut from 412,675 rows to its first 206,337, in a copy, as a download that stopped part way would be. The monitors were measured on the copy with the same code as step 14.

| Monitor | On the real file | Value on the halved copy | Result | On failure |
|---|---|---|---|---|
| Rows read from the full Open Payments file | pass | 15,498,687 | pass | stop |
| Share of the class's payment rows with no NPI | pass | 0.1% | pass | warn |
| Change in the class's prescribing rows from last year | pass | -47.2% | **FAIL** | stop |
| Rows that repeat a prescriber and drug within a year | pass | 0 | pass | stop |
| Prescribing rows whose NPI is not ten digits | pass | 0 | pass | stop |
| Prescribing rows with 10 or fewer claims, which the file should never hold | pass | 0 | pass | stop |
| Share of prescribing rows whose patient count is hidden | pass | 44.9% | pass | warn |
| Brand names in the class's rows that settings.json does not list | pass | 0 | pass | warn |
| Change in the class's claims from last year | pass | -32.3% | **FAIL** | warn |
| Change in the brand's claims from last year | pass | -100.0% | **FAIL** | warn |
| Share of the brand's paid recipients found among the class's prescribers | pass | 45.0% | **FAIL** | warn |
| Share of this project's physicians found among the class's prescribers | pass | 18.1% | **FAIL** | warn |
| For people in both files, share whose cleaned last name is the same | pass | 97.7% | pass | warn |
| For people in both files, share whose state is the same | pass | 98.5% | pass | warn |
| For people in both files with a specialty that can be compared, share whose specialty group is the same | pass | 96.8% | pass | warn |

Monitors that fail and stop: prescribing_rows_change.
The monitor this defect is for, prescribing_rows_change: it fails and stops the job, as it should.

The halved copy and the two untouched extracts are in data/prescribing/defect/, for the Databricks run that must stop.
