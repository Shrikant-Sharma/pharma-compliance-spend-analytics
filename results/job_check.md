# The job's tables against step 12

The Spark job's parquet tables in data/prescribing/tables, against the pandas step's results.

| What | Step 12 (pandas) | The job (Spark) | Result |
|---|---|---|---|
| Prescriber-years in silver (2024 and 2023) | 536,813 | 536,813 | same |
| Prescribers, High (top 10%) | 27,574 | 27,574 | same |
| Class claims, High (top 10%) | 14,706,869 | 14,706,869 | same |
| Prescribers, Low (bottom 50%) | 138,483 | 138,483 | same |
| Class claims, Low (bottom 50%) | 3,176,630 | 3,176,630 | same |
| Prescribers, Middle (next 40%) | 110,598 | 110,598 | same |
| Class claims, Middle (next 40%) | 11,552,841 | 11,552,841 | same |
| Brand share, all prescribers (in millionths) | 200,052.962 | 200,052.962 | same |
| Prescribers on the target list | 36,105 | 36,105 | same |
| Target NPIs in one list and not the other | 0 | 0 | same |
| Brand claims, change 2023 to 2024 | -3,984 | -3,984 | same |
| Prescribers who left the file | -167,366 | -167,366 | same |
| Prescribers new to the file | 177,773 | 177,773 | same |
| Mix | 404,498.23 | 404,498.23 | same |
| Rate | -418,889.23 | -418,889.23 | same |

15 of 15 the same.
