# Run summary: my numbers beside the build's

My run of 2026-11-30, on Windows 10 (10.0.26320), AMD Ryzen 7 4800H with Radeon Graphics, 16 threads.

Packages: Python 3.11.9, numpy 2.4.4, pandas 2.3.3, pyarrow 26.0.1, pyspark 3.5.3, pytest 9.2.0, Java openjdk version "17.0.19" 2026-04-21.

Sources: the 2024 Open Payments general payments file (OP_DTL_GNRL_PGYR2024_P06302026_06032026.csv, last modified Tue, 02 Jun 2026 10:02:30 GMT), and CMS's Medicare Part D Prescribers by Provider and Drug, data years 2024 and 2023, through its data service.

The reference is the build of November 23, 2026, on Linux with Python 3.13, the same pinned packages, and the same two publications. Numbers are compared as parsed values, not as bytes, and count as the same when they agree to nine significant digits.

**454 of 454 numbers are the same as the build's. The target list: the same 47,214 rows and values.**

## The numbers that matter

| What | The build, Nov 23 | My run, 2026-11-30 | Result |
|---|---|---|---|
| Payment rows read from the full 2024 file | 15,498,687 | 15,498,687 | same |
| Payment rows naming a product of the class | 208,343 | 208,343 | same |
| Payment rows naming Xarelto | 77,621 | 77,621 | same |
| Prescribing rows, 2024 | 412,675 | 412,675 | same |
| Prescribing rows, 2023 | 390,726 | 390,726 | same |
| Prescribers of the class, 2024 | 276,655 | 276,655 | same |
| Class claims, 2024 | 29,436,340 | 29,436,340 | same |
| Class claims, 2023 | 26,561,216 | 26,561,216 | same |
| Project physicians found among the class's prescribers | 68,910 | 68,910 | same |
| ... as a share of the project's 288,942 | 23.8% | 23.8% | same |
| Class prescribers who are in the project | 24.9% | 24.9% | same |
| Class claims those prescribers hold | 39.3% | 39.3% | same |
| Class prescribers who are NPs or PAs | 89,531 | 89,531 | same |
| High tier: prescribers | 27,574 | 27,574 | same |
| High tier: fewest class claims | 246 | 246 | same |
| High tier: share of class claims | 50.0% | 50.0% | same |
| Low tier: brand share | 12.1% | 12.1% | same |
| Target rule: class claims floor | 108 | 108 | same |
| Target list: prescribers | 47,214 | 47,214 | same |
| Target list: share of all prescribers | 17.1% | 17.1% | same |
| Target list: share of class claims | 51.5% | 51.5% | same |
| Target list: brand share | 15.0% | 15.0% | same |
| Target list: no brand row | 4,313 | 4,313 | same |
| Brand share of the class, 2024 | 20.0% | 20.0% | same |
| Brand claims, 2023 | 5,892,811 | 5,892,811 | same |
| Brand claims, 2024 | 5,888,827 | 5,888,827 | same |
| Change: prescribers who left the file | -167,366 | -167,366 | same |
| Change: prescribers new to the file | 177,773 | 177,773 | same |
| Change: mix | 404,498 | 404,498 | same |
| Change: rate | -418,889 | -418,889 | same |
| Change: total | -3,984 | -3,984 | same |
| Prescribers in both years | 221,336 | 221,336 | same |
| Payment records naming the brand | 77,621 | 77,621 | same |
| Their dollars | $5,217,597 | $5,217,597 | same |
| Their median | $19.29 | $19.29 | same |
| Paid recipients found among the prescribers | 59.0% | 59.0% | same |
| Brand share, no payment naming the brand | 18.9% | 18.9% | same |
| Brand share, paid over $1,000 | 51.7% | 51.7% | same |
| Prescribers paid over $1,000 | 224 | 224 | same |
| Recipients truly in the prescriber file (of 8,000) | 5,319 | 5,319 | same |
| Exact matching: precision | 99.1% | 99.1% | same |
| Exact matching: recall | 91.0% | 91.0% | same |
| Exact matching: wrong matches | 43 | 43 | same |
| At 0.92: precision | 97.0% | 97.0% | same |
| At 0.92: recall | 94.1% | 94.1% | same |
| At 0.92: wrong matches | 157 | 157 | same |
| At 0.90: wrong matches | 270 | 270 | same |
| Monitor: last name agrees | 97.7% | 97.7% | same |
| Monitor: state agrees | 98.6% | 98.6% | same |
| Monitor: specialty group agrees | 96.8% | 96.8% | same |
| Monitor: hidden patient counts | 54.6% | 54.6% | same |

## Every number, by file

| File | Numbers the same | Text the same |
|---|---|---|
| class_payments_profile.json | 8 of 8 | 1 of 1 |
| prescribing_profile.json | 28 of 28 | 2 of 2 |
| prescribing_layer.json | 312 of 312 | 85 of 85 |
| name_matching.json | 73 of 73 | 12 of 12 |
| monitors.json | 33 of 33 | 75 of 75 |
| target_list.csv | 283,284 of 283,284 cells | 47,214 rows in my run, 47,214 in the build, 47,214 NPIs in both |

## What differs

Nothing. Every number and every text field is the same as the build's.

## The run's checks

| Check | Result |
|---|---|
| Half the 2024 rows in a copy: prescribing_rows_change fails and stops | pass |
| The job's tables against step 12: 15 of 15 the same | pass |
| The job on the halved copy: stopped at monitors, nothing built | pass |

Every line is in results/run_comparison.csv. The run's own output is results/run_log.txt.
