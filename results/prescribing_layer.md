# The prescribing layer: direct oral anticoagulants, brand Xarelto

Public Medicare Part D prescribing data, 2024 and 2023, beside public Open Payments data for 2024.

## 1. The join

68,910 of this project's 288,942 physicians (23.8%) prescribed the class in 2024 at a level the file shows. Seen from the other side, 68,910 of the class's 276,655 prescribers (24.9%) are in the project, and they hold 39.3% of the class's claims. 89,531 of the class's prescribers are nurse practitioners or physician assistants, who are not in the project's physician file.

## 2. Segments and the target list

| Volume tier | Prescribers | Fewest class claims | Share of class claims | Brand share |
|---|---|---|---|---|
| High (top 10%) | 27,574 | 246 | 50.0% | 20.7% |
| Middle (next 40%) | 110,598 | 46 | 39.2% | 21.3% |
| Low (bottom 50%) | 138,483 | 11 | 10.8% | 12.1% |

Target rule: class claims at or above the 75th percentile (108 claims) and a brand share of at most 20%. 36,105 prescribers meet it (13.1% of all). They hold 39.5% of the class's claims and give the brand 12.8% of them. 4,313 have no row for the brand at all, which means 0 to 10 claims: at this volume that is a share of at most 8.5%, so they still meet the rule.

## 3. The brand's share of the class

Overall: 20.0%.

| Specialty | Prescribers | Class claims | Brand share |
|---|---|---|---|
| Internal Medicine | 60,014 | 6,662,823 | 18.7% |
| Cardiology | 17,488 | 5,938,153 | 22.1% |
| Family Practice | 63,981 | 5,770,300 | 19.9% |
| Nurse Practitioner | 66,617 | 4,637,635 | 18.4% |
| Physician Assistant | 22,914 | 1,521,452 | 19.8% |
| Interventional Cardiology | 4,240 | 1,259,940 | 22.5% |
| Clinical Cardiac Electrophysiology | 2,471 | 964,352 | 20.9% |
| Hematology-Oncology | 6,434 | 518,736 | 26.5% |
| General Practice | 3,398 | 305,275 | 23.6% |
| Geriatric Medicine | 1,409 | 299,502 | 16.0% |
| Hospitalist | 6,286 | 267,648 | 10.5% |
| Pharmacist | 365 | 200,794 | 13.3% |
| Medical Oncology | 2,014 | 129,015 | 26.6% |
| Emergency Medicine | 1,168 | 108,160 | 15.8% |
| Vascular Surgery | 1,897 | 101,118 | 45.7% |
| Advanced Heart Failure and Transplant Cardiology | 676 | 100,736 | 17.6% |

Highest by state: PR 36.7%, NM 27.2%, NE 27.1%, DE 26.9%, MN 24.7%. Lowest: MA 15.9%, ME 15.8%, ID 15.7%, OR 15.6%, VT 14.0%.

## 4. The change in the brand's claims, 2023 to 2024

Brand claims went from 5,892,811 to 5,888,827: -3,984. The class went from 26,561,216 to 29,436,340.

| In this order | Claims |
|---|---|
| The data: rows, prescribers and duplicates checked first | 0 duplicate rows |
| Prescribers who left the file (38,822) | -167,366 |
| Prescribers new to the file (55,319) | +177,773 |
| Mix: the same prescribers (221,336) wrote more of the class, at last year's share | +404,498 |
| Rate: the brand's share fell or rose for each of them | -418,889 |
| Total | -3,984 |

## 5. Payments beside prescribing

77,621 payment records in 2024 name the brand, $5,217,597 in all, with a median of $19.29. The two largest kinds: compensation for services other than consulting, 894 records and $2,613,832; food and beverage, 75,663 records and $2,081,530. 35,514 recipients have an NPI, and 20,966 of them (59.0%) are among the class's prescribers.

| Payments naming the brand, 2024 | Prescribers | Median class claims | Brand share |
|---|---|---|---|
| No payment naming the brand | 255,689 | 43 | 18.9% |
| Up to $100 | 17,398 | 115 | 24.0% |
| $100 to $1,000 | 3,344 | 130 | 27.7% |
| Over $1,000 | 224 | 468 | 51.7% |

Inside one group, high-volume cardiology: No payment naming the brand: 8,156 prescribers, brand share 20.5%; Up to $100: 3,348 prescribers, brand share 24.0%; $100 to $1,000: 748 prescribers, brand share 28.6%; Over $1,000: 139 prescribers, brand share 51.7%.

These rows sit side by side. They do not show that a payment changes prescribing. A company pays the prescribers it already works with, larger prescribers are visited more, and both files cover one year.
