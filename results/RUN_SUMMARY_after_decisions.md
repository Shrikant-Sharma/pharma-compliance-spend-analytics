# Run summary after my decisions: my numbers beside the build's

My run of 2026-11-30, on Windows 10 (10.0.26320), AMD Ryzen 7 4800H with Radeon Graphics, 16 threads.

Packages: Python 3.11.9, numpy 2.4.4, pandas 2.3.3, pyarrow 26.0.1, pyspark 3.5.3, pytest 9.2.0, Java openjdk version "17.0.19" 2026-04-21.

Sources: the 2024 Open Payments general payments file (OP_DTL_GNRL_PGYR2024_P06302026_06032026.csv, last modified Tue, 02 Jun 2026 10:02:30 GMT), and CMS's Medicare Part D Prescribers by Provider and Drug, data years 2024 and 2023, through its data service.

The reference is the build of November 23, 2026, on Linux with Python 3.13, the same pinned packages, and the same two publications. Numbers are compared as parsed values, not as bytes, and count as the same when they agree to nine significant digits.

Settings changed since the build: settings.json, monitors.json. Numbers that depend on them differ by design. RUN_SUMMARY.md keeps the comparison made with the build's settings.

**428 of 454 numbers are the same as the build's. The target list: DIFFERENT, see below.**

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
| Target list: prescribers | 47,214 | 36,105 | **different** |
| Target list: share of all prescribers | 17.1% | 13.1% | **different** |
| Target list: share of class claims | 51.5% | 39.5% | **different** |
| Target list: brand share | 15.0% | 12.8% | **different** |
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
| prescribing_layer.json | 298 of 312 | 85 of 85 |
| name_matching.json | 65 of 73 | 1 of 12 |
| monitors.json | 29 of 33 | 60 of 75 |
| target_list.csv | 216,630 of 216,630 cells | 36,105 rows in my run, 47,214 in the build, 36,105 NPIs in both |

## What differs

| File | Where | The build | My run |
|---|---|---|---|
| prescribing_layer.json | targets.also_in_the_project | 17807 | 13069 |
| prescribing_layer.json | targets.by_group.All other | 2161 | 1724 |
| prescribing_layer.json | targets.by_group.Cardiology | 12617 | 9453 |
| prescribing_layer.json | targets.by_group.Family practice | 9681 | 7261 |
| prescribing_layer.json | targets.by_group.Hematology and oncology | 914 | 633 |
| prescribing_layer.json | targets.by_group.Internal medicine | 11967 | 9355 |
| prescribing_layer.json | targets.by_group.Nurse practitioner | 7563 | 5972 |
| prescribing_layer.json | targets.by_group.Physician assistant | 2311 | 1707 |
| prescribing_layer.json | targets.class_claims_they_hold | 15173050.0 | 11637365.0 |
| prescribing_layer.json | targets.prescribers | 47214 | 36105 |
| prescribing_layer.json | targets.rule.brand_share_at_most | 0.25 | 0.2 |
| prescribing_layer.json | targets.share_of_all_prescribers | 0.1706602085630117 | 0.1305055032441127 |
| prescribing_layer.json | targets.share_of_class_claims | 0.5154530080845648 | 0.39534007964305345 |
| prescribing_layer.json | targets.their_brand_share | 0.15036357225475433 | 0.12799177477031956 |
| name_matching.json | at_the_chosen_cut_off.cut_off | 0.92 | 0.96 |
| name_matching.json | at_the_chosen_cut_off.matches_made | 5163 | 5033 |
| name_matching.json | at_the_chosen_cut_off.precision | 0.9695913228742978 | 0.9843035962646532 |
| name_matching.json | at_the_chosen_cut_off.recall | 0.9411543523218651 | 0.9313780785862004 |
| name_matching.json | at_the_chosen_cut_off.right | 5006 | 4954 |
| name_matching.json | at_the_chosen_cut_off.tied_and_left_unmatched | 27 | 21 |
| name_matching.json | at_the_chosen_cut_off.wrong | 157 | 79 |
| name_matching.json | chosen_cut_off | 0.92 | 0.96 |
| name_matching.json | example_pairs.found_only_by_fuzzy[0] | SOTOMONTE ARIZA, JUAN / SOTOMONTE ARIZA, JUAN CARLOS (0.95) | OSBORNE, LA DONNA / OSBORNE, LADONNA (0.99) |
| name_matching.json | example_pairs.found_only_by_fuzzy[1] | OSBORNE, LA DONNA / OSBORNE, LADONNA (0.99) | VAN RIESSEN, JAMES / VANRIESSEN, JAMES (0.99) |
| name_matching.json | example_pairs.found_only_by_fuzzy[2] | VAN RIESSEN, JAMES / VANRIESSEN, JAMES (0.99) | VALURE, ELIZABETH / VALURE, ELIZABETH ANN (0.98) |
| name_matching.json | example_pairs.found_only_by_fuzzy[3] | VALURE, ELIZABETH / VALURE, ELIZABETH ANN (0.98) | MANIAR, MIHER / MANIAR, MIHIR (0.96) |
| name_matching.json | example_pairs.found_only_by_fuzzy[4] | LEUNG, WAI LAP / LEUNG, WAI (0.95) | WALLACE, MELAINE / WALLACE, MELANIE (0.99) |
| name_matching.json | example_pairs.found_only_by_fuzzy[5] | AUSTREIM, MELISSA / AUSTREIM KRELL, MELISSA (0.95) | ATTIA, NADAR / ATTIA, NADER (0.96) |
| name_matching.json | example_pairs.wrong[1] | HAWKINS, DAVID / HARKINS, DAVID (0.95) | PATEL, EKTABEN / PATEL, EKTA (0.97) |
| name_matching.json | example_pairs.wrong[2] | PATEL, EKTABEN / PATEL, EKTA (0.97) | SINGH, SUNDEEP / SINGH, SANDEEP (0.97) |
| name_matching.json | example_pairs.wrong[3] | HAM, ASHLEY / HAM, HALEY (0.95) | HILL, LINDA / HILL, LINDSAY (0.98) |
| name_matching.json | example_pairs.wrong[4] | WILSON, REBECCA / WILSON, REBEKKAH (0.95) | JACKSON, ALLISON / JACKSON, ALISON (0.98) |
| name_matching.json | example_pairs.wrong[5] | HARVEY, JAMES / HARTY, JAMES (0.93) | PATEL, PRITESH / PATEL, PRIYESH (0.97) |
| monitors.json | [brand_claims_change].max | 0.1 | 0.05 |
| monitors.json | [brand_claims_change].min | -0.1 | -0.05 |
| monitors.json | [brand_claims_change].owner | to be named | Brand analytics lead |
| monitors.json | [brand_names_not_in_settings].owner | to be named | Brand analytics lead |
| monitors.json | [class_claims_change].max | 0.15 | 0.2 |
| monitors.json | [class_claims_change].min | -0.15 | 0.0 |
| monitors.json | [class_claims_change].owner | to be named | Brand analytics lead |
| monitors.json | [class_payment_rows_without_npi].owner | to be named | Pipeline owner |
| monitors.json | [duplicate_prescriber_drug_rows].owner | to be named | Pipeline owner |
| monitors.json | [last_name_agreement].owner | to be named | Data steward (people and matching) |
| monitors.json | [npi_not_ten_digits].owner | to be named | Pipeline owner |
| monitors.json | [paid_recipients_found_among_prescribers].owner | to be named | Data steward (people and matching) |
| monitors.json | [patient_count_hidden_share].owner | to be named | Pipeline owner |
| monitors.json | [payments_rows_read].owner | to be named | Pipeline owner |
| monitors.json | [prescribing_rows_change].owner | to be named | Pipeline owner |
| monitors.json | [project_physicians_found_among_prescribers].owner | to be named | Data steward (people and matching) |
| monitors.json | [rows_under_the_publication_floor].owner | to be named | Pipeline owner |
| monitors.json | [specialty_agreement].owner | to be named | Data steward (people and matching) |
| monitors.json | [state_agreement].owner | to be named | Data steward (people and matching) |


The target list: 36,105 rows in my run, 47,214 in the build, 36,105 NPIs in both, 0 cells that differ.

## The run's checks

| Check | Result |
|---|---|
| Half the 2024 rows in a copy: prescribing_rows_change fails and stops | pass |
| The job's tables against step 12: 15 of 15 the same | pass |
| The job on the halved copy: stopped at monitors, nothing built | pass |

Every line is in results/run_comparison.csv. The run's own output is results/run_log.txt.
