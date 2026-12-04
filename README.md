# Payment Transaction Anomaly Detection

> Statistical screening of public CMS Open Payments data: within-specialty outlier rules, an Isolation Forest beside them, a Tableau dashboard, and, since version 2, a prescribing layer on public Medicare Part D data with name matching measured against a key, data-quality monitors and a Databricks job.

[![tests](https://github.com/Shrikant-Sharma/pharma-compliance-spend-analytics/actions/workflows/tests.yml/badge.svg)](https://github.com/Shrikant-Sharma/pharma-compliance-spend-analytics/actions/workflows/tests.yml)

An independent project on public data. The repository keeps its first name, pharma-compliance-spend-analytics.

**Status, November 30, 2026.** The notebooks' code (version 1, May 2026) is unchanged; the committed output files and three output cells of notebook 03 no longer show physicians' names. Version 2 adds the scripts in `pipeline/` and `databricks/`, 31 offline checks, 15 data-quality monitors and a limits section. I ran every version 2 step on my own Windows laptop on November 30, 2026, from fresh downloads of the public files: all 454 numbers and the 47,214-row target list of the November 23 build came out the same (`results/RUN_SUMMARY.md`). I then made the three open decisions ([DECISIONS.md](DECISIONS.md)), and the numbers below use them. The same day the job ran in Databricks Free Edition on Delta tables, matched my laptop to the claim, and stopped at its monitors when fed a halved file. Read [Limits](#limits) before any number here.

**Main result (my run, November 30, 2026).** A brand's claims looked flat, down 3,984 from 2023 to 2024. Taken in a fixed order, that was two moves of about 400,000 claims: +404,498 as the drug class grew, and -418,889 as the brand's share of it fell from 22.2% to 20.0%.

**My decisions** ([DECISIONS.md](DECISIONS.md)): a target list of high-volume prescribers below the brand's national share of 20%; a name-match cut-off of 0.96, because a wrong match costs more than a missed one; and monitor limits set from five years of CMS totals.

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg?logo=python&logoColor=white)](https://www.python.org)
[![Pandas](https://img.shields.io/badge/Pandas-2.0%2B-150458.svg?logo=pandas&logoColor=white)](https://pandas.pydata.org)
[![Scikit-learn](https://img.shields.io/badge/Scikit--learn-1.4%2B-F7931E.svg?logo=scikit-learn&logoColor=white)](https://scikit-learn.org)
[![PySpark](https://img.shields.io/badge/PySpark-3.5%20%7C%204.1-E25A1C.svg?logo=apachespark&logoColor=white)](https://spark.apache.org/docs/latest/api/python/)
[![Snowflake](https://img.shields.io/badge/Snowflake-Cloud-29B5E8.svg?logo=snowflake&logoColor=white)](https://www.snowflake.com)
[![Databricks](https://img.shields.io/badge/Databricks-Delta%20Lake-FF3621.svg?logo=databricks&logoColor=white)](https://www.databricks.com)
[![Tableau](https://img.shields.io/badge/Tableau-Public-E97627.svg?logo=tableau&logoColor=white)](https://public.tableau.com/app/profile/shrikant.sharma)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**🔗 [Live Interactive Dashboard on Tableau Public →](https://public.tableau.com/views/pharma_compliance_dashboard/GeographicSpecialtyOverview?:language=en-US&:sid=&:redirect=auth&:display_count=n&:origin=viz_share_link)**

![Feature distributions](output/feature_distributions.png)

---

## Why This Project

The Sunshine Act requires pharmaceutical and medical-device manufacturers to publicly report every payment to U.S. physicians. In the publication the notebooks used, the 2024 CMS Open Payments data held **16.16 million records totaling $13.18 billion** across its files. The general payments file alone held 15,498,687 rows in the June 2026 publication, which version 2 reads in full. Far more than any team can review by hand.

This project answers a question compliance teams ask every quarter: *"Of all the physicians who received payments this year, which ones should we investigate first?"*

The system combines two complementary statistical methods with a compliance-specific domain rule to produce a **tiered triage queue** that focuses human review on the highest-risk relationships first. The methods are standard screening statistics, applied here to publicly available federal data. A flag is a reason to look. It is not a finding about anyone.

---

## Pipeline

```
┌─────────────────────────────┐
│ CMS Open Payments 2024 CSV  │
│ 16.16M records, ~6 GB       │
└──────────────┬──────────────┘
               │ chunked read (500K rows × 32)
               │ filter: physicians only
               │ filter: drop null NPI / amount
               │ random 10% sample (seed=42)
               ▼
┌─────────────────────────────┐
│ Sampled transactions        │
│ ~989K rows × 10 columns     │
└──────────────┬──────────────┘
               │ groupby NPI + derived features
               ▼
┌─────────────────────────────┐
│ HCP-level table             │
│ ~288K HCPs × 5 features     │
│ - total_payment_value       │
│ - payment_frequency         │
│ - avg_payment_size          │
│ - n_unique_states           │
│ - top_company_share         │
└──────────────┬──────────────┘
               │ within-specialty z-score (3 features)
               │ global IQR outliers (3 features)
               │ compliance concentration rule
               ▼
┌─────────────────────────────┐
│ Tiered risk classifier      │
│ HIGH / MEDIUM / LOW / NONE  │
└──────────────┬──────────────┘
               │
               ▼
┌─────────────────────────────┐
│ Tableau Public dashboard    │
│ Geographic + Specialty +    │
│ Company + Trend + Detail    │
└─────────────────────────────┘
```

---

## Key Design Decisions

| Decision | Choice | Why |
|---|---|---|
| **Filter to physicians only** | Drop teaching hospitals & non-physician practitioners | Cleanest analytical unit: every physician has a unique NPI, specialty, and state. Mixing in teaching hospitals (no specialty) would corrupt specialty-level z-scores. |
| **10% random sample** | `frac=0.1`, `random_state=42` | The full 16M-row file doesn't fit comfortably in 16 GB RAM. A random sample preserves distributional shape, which is what z-score and IQR rely on. The same code runs on the full file with one parameter change. |
| **Z-score within specialty** | Group by `Covered_Recipient_Specialty_1`, min 30 HCPs/specialty | Different specialties have wildly different payment baselines. Orthopedic surgeons routinely receive larger device payments than pediatricians; a single global z-score would flag entire specialties rather than unusual individuals. |
| **Both z-score AND IQR** | Compute both, combine in tier logic | The CMS payment distribution is heavily right-skewed (median $21, max $3.2M). Right-skew inflates the standard deviation enough that even genuine outliers fall below z=2. IQR catches what z-score misses. **Receipt: on `total_payment_value`, IQR flagged 30,223 HCPs that z-score missed.** |
| **Concentration with monetary floor** | `top_company_share > 0.7 AND total_payment_value > $500` | The median `top_company_share` is 1.0 (half of all HCPs received a single payment from a single rep). A naïve concentration flag would alert on 50%+ of physicians. The $500 floor strips out the casual food-and-beverage population and leaves the relationships that actually involve compensation. |
| **Tiered classifier (not binary)** | HIGH / MEDIUM / LOW / NONE based on signal count | A binary "flagged / not flagged" output is unusable when 17% of the population qualifies. Tiering gives the compliance team a triage queue: HIGH first (1.7%, manageable manual review), automated rules for MEDIUM/LOW. |

---

## Results

### Tier breakdown (288,942 HCPs total)

| Tier | Count | % of total | What it represents |
|---|---|---|---|
| **HIGH** | 4,819 | 1.67% | All three signals fire: the actionable manual-review queue |
| **MEDIUM** | 23,423 | 8.11% | High value with concentration, or high value with high frequency |
| **LOW** | 22,772 | 7.88% | Single statistical signal, no concentration |
| **NONE** | 237,928 | 82.34% | Below all thresholds |

---

## ML Anomaly Detection Layer: Isolation Forest

After building the rule-based screen, I added an unsupervised ML layer to answer a question every compliance team eventually asks: *what does each method catch that the other misses?*

### Method

- **Model:** Isolation Forest (`n_estimators=200`, `contamination=0.02`, `random_state=42`) on the same 5 engineered features used by the rules.
- **Why this model:** unsupervised (CMS provides no labels), multivariate (catches feature *combinations* rules can't express), tree-based (no feature scaling required given the wildly different feature scales).
- **Why `contamination=0.02`:** matched to the rule-based HIGH rate (1.67%) so the flag volumes are comparable. Identical contamination would over-anchor; 0.02 gives ML modest room to disagree while keeping the comparison interpretable.

### Results: agreement between methods

| | ML flagged | ML inlier | Total |
|---|---|---|---|
| **Rule HIGH** | 1,600 | 3,219 | 4,819 |
| **Not rule HIGH** | 4,179 | 279,944 | 284,123 |
| **Total** | 5,779 | 283,163 | 288,942 |

| Metric | Value |
|---|---|
| Jaccard similarity | 0.178 |
| % of rule-HIGH also flagged by ML | 33.2% |
| % of ML flags also rule-HIGH | 27.7% |
| Cohen's kappa (chance-corrected agreement) | 0.289 |

### Finding: three distinct archetypes

The disagreement is the finding. Methods catch structurally different patterns:

| Archetype | Group | n | Median total | Median avg pmt | Top company share | Typical specialties |
|---|---|---|---|---|---|---|
| **Captured specialist** | BOTH | 1,600 | $13,742 | $828 | 0.93 | Orthopedic surgery, dental |
| **Captured generalist** | RULE_ONLY | 3,219 | $3,070 | $254 | 0.91 | General practice, cardiology, oncology, pediatrics |
| **Industry consultant** | ML_ONLY | 4,179 | $13,111 | **$1,529** | 0.63 | Dermatology, oncology, rheumatology, advanced cardiology |

**1. Captured specialists (BOTH).** Both methods agree on the unambiguous compliance leads, high-volume device-manufacturer relationships in orthopedic surgery and dental. Top 5 most-anomalous-by-ML in this group are dominated by Stryker, Zimmer Biomet, Skeletal Dynamics, and Align Technology. This is the consensus triage queue.

**2. Captured generalists (RULE_ONLY).** Rules surface 3,219 physicians outside high-spend specialties who receive modest absolute totals (~$3K median) but heavily concentrated payments from a single manufacturer (≥91% top share). ML doesn't isolate them because in absolute multivariate space they look ordinary. **This is precisely why pure-ML is risky for compliance**, small-dollar captured-prescriber patterns are exactly the cases where the *pattern* matters more than the magnitude. Rules win this category.

**3. Industry consultants (ML_ONLY).** ML surfaces 4,179 physicians who earn high totals across *many* manufacturers, diversified industry influence rather than single-firm capture. Median average payment is $1,529, the highest of any group, and ~63% top-company-share means most payments come from secondary sources. Rules cannot catch them because the concentration signal explicitly excludes diversified physicians. ML catches them via the combination: high magnitude + high per-payment + multi-state + diversified manufacturers is an isolated combination in feature space. This is the multivariate signal pure-rules cannot express.

### What the visualization shows

![Three compliance archetypes](output/figures/rules_vs_ml_archetypes.png)

X-axis is concentration (0 = diversified, 1 = single manufacturer). Y-axis is total payment value, log scale. BOTH (red) and RULE_ONLY (blue) cluster on the right, concentrated relationships. **ML_ONLY (orange) sits on the upper LEFT**, physicians with large totals and diversified manufacturer mix. That left-side cluster is the regime no rule-based system can reach.

### If both were used

A review process could run both detectors and triage each archetype separately:

- **BOTH** → highest priority, both signals fire.
- **RULE_ONLY** → review for captured-prescriber patterns in low-spend specialties.
- **ML_ONLY** → review for industry-consultant patterns; candidates for *new rule definitions* (e.g., "diversified high-magnitude relationships").

Either method alone misses ~67–72% of what the other catches. The pair is strictly stronger.

### Top HIGH-tier physicians by the screen

Of the top 10 HIGH-risk physicians by total payment value, **9 of 10 are orthopedic specialists**, with **8 of 10 receiving over 99% of their payments from a single device manufacturer**:

| Rank | Specialty | State | Total Paid | Frequency | Top Company | Share |
|---|---|---|---|---|---|---|
| 1 | Adult Reconstructive Orthopedic Surgery | ID | $3,200,055 | 14 | Zimmer Biomet | 100% |
| 2 | Vascular & Interventional Radiology | AZ | $1,813,137 | 13 | Boston Scientific | 100% |
| 3 | Orthopaedic Surgery | NY | $950,342 | 19 | Arthrex | 100% |
| 4 | Orthopaedic Sports Medicine | IL | $808,444 | 10 | Arthrex | 94% |
| 5 | Orthopaedic Surgery | IL | $543,748 | 29 | Stryker | 100% |
| 6 | Orthopaedic Surgery | MN | $442,356 | 11 | Stryker | 100% |
| 7 | Orthopaedic Surgery | GA | $435,248 | 9 | Stryker | 100% |
| 8 | Adult Reconstructive Orthopedic Surgery | NY | $312,872 | 19 | Stryker | 100% |
| 9 | Orthopaedic Surgery | WI | $302,522 | 22 | Stryker | 100% |
| 10 | Orthopaedic Surgery | NY | $265,922 | 18 | Smith+Nephew | 86% |

**Interpretation:** Orthopedic surgeons are the highest-leverage prescribers for joint-replacement and sports-medicine devices. The top 10 list reveals a structural pattern. Four manufacturers (Stryker, Arthrex, Zimmer Biomet, Boston Scientific) collectively dominate orthopedic-physician compensation. This is exactly the kind of concentration the Sunshine Act was designed to make visible.

---

## Limits

- **A flag is not a finding.** The tiers, the "archetypes" and the top-ten table are statistical screens on public data. Payments such as royalties to surgeons for devices they helped design are lawful and expected, and they are large and come from one company by nature. Nothing here shows wrongdoing by any person or company, and no outcome data exists to check a flag against, so results are flag rates, not precision.
- **The notebooks work on a 10% sample of payment rows.** Sampling rows and then adding them up by physician understates each physician's total and count, and misses physicians whose few payments were not drawn. The 288,942 physicians are those who appear in the sample. Version 2's step 10 reads every row of the file, but only for the products of one drug class.
- **Physicians only.** The notebooks drop teaching hospitals and non-physician practitioners.
- **One program year,** and CMS republishes each year's file as records are corrected, so counts differ a little between publications.
- **The prescribing data is Medicare Part D only.** No commercial plans, Medicaid or cash. A prescriber and drug with 10 or fewer claims is left out of the file, and patient counts of 1 to 10 are hidden. Rows are yearly totals for a prescriber and drug: there is no patient-level data, so nothing about switching or persistence. It may not show a prescriber's whole practice. Drug cost is before manufacturer rebates. There is no account hierarchy and no sales call data. It is not IQVIA, Komodo or Veeva data.
- **Payments beside prescribing is a description, not a cause.** See the note under that table.
- **The Databricks job ran twice, by hand,** in Databricks Free Edition on November 30, 2026. It has no schedule, and nothing here is a production pipeline.
- **Name-match rates rest on one sample** of 8,000 payment recipients.
- **The monitor limits rest on thin history.** The year-over-year limits use five years of CMS's own totals; the others use one year of joins.

---

## Version 2: the prescribing layer

Public Medicare Part D prescribing data for one drug class, beside this project's payments data. The class, the brand and the target rule are settings in `settings.json`, and my choices and reasons are in [DECISIONS.md](DECISIONS.md). The build uses the direct oral anticoagulants (apixaban, rivaroxaban, dabigatran, edoxaban) with Xarelto as the brand: 412,675 prescriber-and-drug rows for 276,655 prescribers in 2024, and 390,726 rows in 2023.

One rule of the file shapes everything: a prescriber and drug with 10 or fewer claims is left out. A prescriber with no row for the brand wrote between 0 and 10 claims for it, not zero.

### The join

68,910 of this project's 288,942 physicians (23.8%) prescribed the class in 2024 at a level the file shows. From the other side, 24.9% of the class's prescribers are in the project, and they hold 39.3% of the class's claims. 89,531 of the class's prescribers are nurse practitioners or physician assistants, who are not in the project's physician file.

### Segments and a target list

| Volume tier | Prescribers | Fewest class claims | Share of class claims | Brand share |
|---|---|---|---|---|
| High (top 10%) | 27,574 | 246 | 50.0% | 20.7% |
| Middle (next 40%) | 110,598 | 46 | 39.2% | 21.3% |
| Low (bottom 50%) | 138,483 | 11 | 10.8% | 12.1% |

A tenth of prescribers write half of the class. The low tier's brand share reads low partly because of the publication floor: a small prescriber's brand row is the first to fall under 11 claims.

My target rule: class claims at or above the 75th percentile (108 claims) and a brand share of at most 20%, the brand's own share of the whole class. 36,105 prescribers meet it, 13.1% of all. They hold 39.5% of the class's claims and give the brand 12.8% of them. 4,313 of them have no brand row at all, which at this volume means a share of at most 8.5%, so they still meet the rule. The build's rule allowed a share of up to 25% and gave 47,214 prescribers; at 25%, prescribers above the brand's national share were on a "low share" list. The list is `results/target_list.csv`: NPI, specialty, state and the counts, with no names. It is a segment, not a call list.

### The brand's share of the class

20.0% overall. Among specialties with at least 100,000 class claims it runs from 10.5% for hospitalists to 45.7% for vascular surgery, with cardiology at 22.1%, family practice at 19.9% and internal medicine at 18.7%. By state it runs from 14.0% in Vermont to 27.2% in New Mexico, and 36.7% in Puerto Rico. The full tables are in [results/prescribing_layer.md](results/prescribing_layer.md).

### A year-over-year change, in a fixed order

The brand's claims went from 5,892,811 in 2023 to 5,888,827 in 2024: down 3,984, which looks like nothing happened. The class grew from 26.6 million claims to 29.4 million. Taken in order, the data first, then the mix, then the rate:

| In this order | Claims |
|---|---|
| The data: rows, prescribers and duplicate keys checked first | 0 duplicate rows |
| Prescribers who left the file (38,822) | -167,366 |
| Prescribers new to the file (55,319) | +177,773 |
| Mix: the same 221,336 prescribers wrote more of the class, at last year's share | +404,498 |
| Rate: the brand's share changed for each of them | -418,889 |
| Total | -3,984 |

A flat total hid two moves of about 400,000 claims in opposite directions: the class grew, and the brand's share of it fell from 22.2% to 20.0%. The parts add up exactly. One caution on the rate line: a prescriber whose brand row fell under 11 claims shows as a share of zero, so part of the "rate" is the publication floor.

### Payments beside prescribing

Step 10 reads all 15,498,687 rows of the 2024 general payments file as a stream and keeps the 208,343 that name a product of the class. 77,621 name the brand: $5.2 million in all, with a median of $19.29. Meals are 75,663 of those records and $2.1 million. Speaker and faculty fees are 894 records and $2.6 million. 35,514 recipients have an NPI, and 59.0% of them are among the class's prescribers. The product is matched by name: "XARELTO" in any of a record's five product fields, against the brand name "Xarelto" in the prescribing file.

| Payments naming the brand, 2024 | Prescribers | Median class claims | Brand share |
|---|---|---|---|
| None | 255,689 | 43 | 18.9% |
| Up to $100 | 17,398 | 115 | 24.0% |
| $100 to $1,000 | 3,344 | 130 | 27.7% |
| Over $1,000 | 224 | 468 | 51.7% |

The same pattern holds inside one group, high-volume cardiology: 20.5%, 24.0%, 28.6% and 51.7%.

These rows sit side by side. They do not show that a payment changes prescribing. A company pays the prescribers it already works with, its speakers are chosen among those who use the product, larger prescribers are visited more, and both files cover a single year.

## Version 2: matching people by name, measured against the key

Both public files carry the NPI, so this project joins on it. Many real sources share no key, and people are matched by name. Step 13 pretends the NPI is not there, matches 8,000 payment recipients to the 276,655 prescribers by name and state, and scores the result with the NPI. 5,319 of the 8,000 really are in the prescriber file.

| Rule | Matches made | Wrong | Precision | Recall |
|---|---|---|---|---|
| Exact cleaned name and state, one candidate only | 4,884 | 43 | 99.1% | 91.0% |
| Similarity at least 0.96 (my cut-off) | 5,033 | 79 | 98.4% | 93.1% |
| Similarity at least 0.92 (the build's setting) | 5,163 | 157 | 97.0% | 94.1% |
| Similarity at least 0.88 | 5,472 | 459 | 91.6% | 94.2% |
| Similarity at least 0.85 | 5,837 | 823 | 85.9% | 94.3% |

Similarity is Jaro-Winkler on the cleaned last name (60%) and first name (40%), among candidates in the same state with the same first letter of the last name. Exact matching already finds 91%. Fuzzy matching adds about 3 points of recall, by catching a missing middle name or a space ("VAN RIESSEN" and "VANRIESSEN"), and below 0.92 it adds almost nothing but wrong matches: different people such as "WILKES, ANDREW" and "WILKS, ANDREW". Even exact matching is wrong 43 times, because two people in one state can share a name.

I set the cut-off at 0.96. A payment put on the wrong person's record costs more than a missed match, which goes to a person to look at. 0.92 finds one point more and doubles the wrong matches. I also measured one change of my own: requiring the same city in the block. Wrong matches at 0.96 fell from 79 to 6, but recall fell from 93.1% to 80.1%, because the city agrees for only 82.8% of true pairs. I did not adopt it; the city still breaks ties (`results/change_city_blocking.md`).

## Version 2: data-quality monitors

Fifteen monitors watch the two files and the joins between them. Each has a limit, an owner and a consequence in `monitors.json`: "stop" holds the tables back, "warn" lets them through with a notice. On the build's data all fifteen pass ([results/monitors.md](results/monitors.md)).

| Kind | Monitors |
|---|---|
| Volume | Rows read from the payments file. Change in prescribing rows, class claims and brand claims from last year |
| Keys | Duplicate prescriber-and-drug rows. NPIs that are not ten digits. Payment rows with no NPI |
| The file's own rules | Rows under the publication floor. Share of hidden patient counts. Brand names the settings do not list |
| Joins | Share of paid recipients, and of this project's physicians, found among the prescribers |
| The same person in both files | Last name, state and specialty group agree (97.7%, 98.6% and 96.8% in the build) |

The tests plant a defect for each monitor and check that it fails: a halved file, a duplicated row, a short NPI, a row of 7 claims, a swapped specialty. In my run, a copy of the 2024 extract cut to half failed the row-change monitor and stopped the job (`results/planted_defect.md`).

My limits and owners: the five stop monitors stay as built, since four are hard rules of the files and the fifth (rows within 15% of last year) is twice the largest yearly change from 2019 to 2024. The class's claims warn outside 0% to +20% and the brand's outside -5% to +5%, from five years of CMS's Part D totals (class +8% to +10% a year, Xarelto -0.5% to +2.0%). Each monitor has an owner by role: pipeline owner, brand analytics lead, data steward. The reasons are in [DECISIONS.md](DECISIONS.md).

## Version 2: the pipeline as a Databricks job

`databricks/prescribing_job.py` is one file with four tasks, and `databricks/job.json` defines the job that runs them in order from this repository:

| Task | What it writes |
|---|---|
| bronze | The three extracts as they are, with the load time |
| monitors | Nothing. It checks the bronze tables, and a failed "stop" monitor ends the job here |
| silver | One row for each prescriber and year. Brand payments for each recipient. The five payment features of notebook 03 for each recipient, in Spark SQL |
| gold | Volume tiers, the brand's share by specialty and by state, the target list, and the year-over-year change in its parts |

On a laptop the same code runs with `--format parquet`. On my run its tables matched the pandas step on 15 of 15 checks (`results/job_check.md`).

On November 30, 2026 I ran it in Databricks Free Edition, on serverless compute:

1. A schema `workspace.prescribing` with a volume holding the three extracts, and a second schema `workspace.prescribing_defect` holding the same files with the 2024 extract cut to half.
2. This repository as a Git folder, on the branch being tested.
3. A job `prescribing-layer` with four Python script tasks (`databricks/job.json`) and two job parameters, `source` and `schema`.
4. The first run: all four tasks succeeded and wrote 11 Delta tables. From the SQL editor: 536,813 prescriber-years, 36,105 on the target list, 27,574 in the high tier, and the change as -167,366, +177,773, +404,498, -418,889 and -3,984. Every one equals my laptop.
5. The second run, on the halved copy: bronze loaded, the monitors task failed with `Stopped by: prescribing_rows_change`, and silver and gold never ran.

What the workspace needed that the files did not have: on Databricks the job takes the session Databricks gives it, it finds `settings.json` when run without `__file__`, and the job takes its source and schema as parameters so a bad file can be tested in a schema of its own. The rule tiers and the Isolation Forest stay in the notebooks and are not part of the job.

## Version 2: how to run it

```bash
pip install -r requirements-pipeline.txt
python -m pytest -q                                   # 31 passed, on a small sample in tests/sample
python pipeline/10_fetch_class_payments.py            # reads the full payments file as a stream, about 3 to 20 minutes
python pipeline/11_fetch_prescribing.py               # about 3 minutes
python pipeline/12_prescribing_layer.py
python pipeline/13_name_matching.py                   # about a minute
python pipeline/14_monitors.py
python databricks/prescribing_job.py --task all --source data/prescribing --target data/prescribing/tables --format parquet    # needs Java
```

Or all of it in one go: `python run_all.py` runs steps 10 to 14, a planted defect, the job, its checks and a summary against the reference, and writes `results/run_log.txt`. On Windows, PySpark 3.5 needs Python 3.11, `winutils.exe` under `C:\hadoop\bin`, and Spark on 2 cores; `run_all.py` sets the last two.

The downloads go to `data/prescribing/`, which is not committed. CMS republishes both files, so a later download can give slightly different numbers.

---

## Tech Stack

- **Python** : `pandas`, `numpy`, `scipy`, `scikit-learn` (Isolation Forest), `matplotlib`, `seaborn`
- **PySpark** : notebook 03 (Spark 4.1), and the version 2 job (Spark 3.5)
- **Databricks** : Free Edition, a four-task job on Delta tables, run by hand on November 30, 2026
- **Snowflake** : the findings in SQL
- **Tableau Public** : interactive dashboard
- **pytest and GitHub Actions** : 31 tests on every push
- **Jupyter and Git**

---

## Repository Structure

```
pharma-compliance-spend-analytics/
├── notebooks/                      Version 1: 01 features and rules, 02 Isolation Forest, 03 PySpark
├── sql/snowflake_queries.sql       Version 1: the findings in Snowflake SQL
├── output/                         Version 1: feature tables (no names since Nov 30, 2026; notebook 01 rebuilds them) and figures
├── pipeline/                       Version 2: steps 10 to 14, names.py, monitors.py, common.py
├── databricks/                     Version 2: prescribing_job.py and job.json
├── tests/                          Version 2: 31 offline checks and a small sample of the public files
├── results/                        Version 2: what each step measured
├── settings.json                   The drug class, the brand, the target rule, the name-match cut-off
├── monitors.json                   Each monitor's limit, owner and consequence
├── DECISIONS.md                    My three decisions, my own change, and the choices built in
├── requirements.txt                The notebooks' environment
└── requirements-pipeline.txt       Version 2's steps and tests, pinned
```

---

## How to Run

### 1. Clone and set up environment

```bash
git clone https://github.com/Shrikant-Sharma/pharma-compliance-spend-analytics.git
cd pharma-compliance-spend-analytics
python -m venv .venv
.venv\Scripts\activate   # Windows
# source .venv/bin/activate  # macOS/Linux
pip install -r requirements.txt
```

### 2. Download the CMS data

The 2024 General Payments file is too large to host on GitHub (~6 GB). Download from CMS:

```
https://download.cms.gov/openpayments/PGYR2024_P06302025_06162025/OP_DTL_GNRL_PGYR2024_P06302025_06162025.csv
```

Save as `data/general_payments_2024.csv`.

### 3. Run the notebook

```bash
jupyter notebook notebooks/01_data_features.ipynb
```

Run all cells. Total runtime: ~3 minutes on a modern laptop.

### 4. Open the Tableau workbook (optional)

The published version is on [Tableau Public](https://public.tableau.com/app/profile/shrikant.sharma/viz/pharma_compliance_dashboard/GeographicSpecialtyOverview). To rebuild locally, use the `output/hcp_features_with_flags.csv` and `output/payments_sampled.csv` (regenerated by the notebook) as data sources in Tableau Desktop.

---

## Snowflake Implementation

After shipping the rule-based and ML detection systems in Pandas, I ported the 989K-row CMS sample to Snowflake to demonstrate the production analytics path. Five SQL queries, captured in [`sql/snowflake_queries.sql`](sql/snowflake_queries.sql), reproduce the key findings from the Pandas EDA in a fully scalable cloud data warehouse.

### Setup

```sql
CREATE DATABASE PHARMA_COMPLIANCE;
CREATE SCHEMA   PHARMA_COMPLIANCE.CMS;

-- payments_sampled.csv loaded via Snowsight wizard;
-- column names normalized via ALTER TABLE RENAME COLUMN.
-- Final table: PHARMA_COMPLIANCE.CMS.PAYMENTS_SAMPLE (988,821 rows × 10 cols)
```

Compute: default `COMPUTE_WH` (X-SMALL, auto-suspends after 10 min). The full query suite runs in under 2 seconds on the 989K-row table.

### Orthopedic surgery: payments concentrate in a few manufacturers

Top manufacturers by total payments within Orthopaedic Surgery, with each one's share of the specialty's total spend:

| Manufacturer | Physicians paid | Total paid (USD) | Share of orthopedic spend |
|---|---:|---:|---:|
| Arthrex, Inc. | 1,629 | $10,531,091 | **21.4%** |
| Stryker Corporation | 4,036 | $8,943,117 | **18.1%** |
| Zimmer Biomet Holdings | 1,257 | $5,778,445 | **11.7%** |
| Smith+Nephew, Inc. | 1,520 | $4,213,432 | **8.5%** |
| DePuy Synthes Products | 117 | $3,951,145 | 8.0% |
| Globus Medical | 691 | $1,495,449 | 3.0% |
| Medtronic, Inc. | 636 | $1,431,317 | 2.9% |

**Top 4 manufacturers capture 59.7% of all orthopedic surgery payments. Top 5 capture 67.7%.** No other specialty in the dataset shows structural concentration at this magnitude.

Notable outlier, **DePuy Synthes pays only 117 physicians but moves $3.95M** ($33,770 per physician, the highest concentration-per-physician of any major orthopedic manufacturer). Arthrex spreads $10.5M across 1,629 physicians ($6,464 per physician). Same specialty, fundamentally different go-to-market patterns.

![Snowflake query: orthopaedic capture](output/figures/snowflake_orthopaedic_capture.png)

### Other findings reproduced in SQL

**Cross-industry manufacturer dispersion:** Stryker leads total payments with only 14,812 transactions; AbbVie has 93,880 transactions (6× more) but lower total. Classic device-royalty vs pharma-marketing structural difference.

**Specialty disparity:** Orthopaedic Surgery is #1 in total spend with 8,901 physicians; Internal Medicine has 41,349 physicians (4.6× more) but ranks below in total dollars. Average per physician differs by an order of magnitude.

**Payment distribution shape (988,821 transactions):**

| Statistic | Value |
|---|---:|
| Mean payment | $220.87 |
| Median (P50) | $21.26 |
| P75 | $33.11 |
| P90 | $137.73 |
| P95 | $458.30 |
| P99 | $3,955.00 |
| Max single payment | $3,199,444.94 |

Mean is roughly 10× median, extreme right skew. This data shape justifies the rule-based system's use of IQR (Q3 + 1.5·IQR) alongside z-score: the long tail inflates standard deviation enough to hide moderate outliers from z-score detection. SQL percentiles confirm what Pandas distribution analysis showed.

### Why Snowflake?

Pandas handles the 989K-row sample comfortably in memory. The full 16M-row dataset doesn't, and a production compliance system would run on the full data across multiple program years, joined to investigation outcomes, refreshed weekly. Snowflake is the canonical platform for that workload in regulated industries: decoupled compute and storage, standard SQL (queries portable to Postgres / BigQuery / Databricks SQL with minor changes), and auto-suspending warehouses that bill only for active compute. The implementation here proves the migration path: same logic, scaled platform.

![Snowflake Database Explorer](output/figures/snowflake_database_explorer.png)

---

## PySpark Implementation

Third execution backend for the same HCP feature-engineering pipeline. Together with Pandas (notebook 01) and Snowflake SQL ([`sql/snowflake_queries.sql`](sql/snowflake_queries.sql)), this completes a deliberate demonstration of platform-fit reasoning for compliance analytics at three different scales.

| Platform | Best for | This project's role |
|---|---|---|
| **Pandas** | In-memory datasets, fast iteration | Built the rule-based and ML detection layers |
| **Snowflake** | Cloud SQL, multi-user analytics | The same findings in SQL, on a cloud warehouse |
| **PySpark** | Distributed ETL, multi-TB pipelines | Demonstrates the migration path beyond single-machine limits |

Notebook: [`notebooks/03_pyspark_pipeline.ipynb`](notebooks/03_pyspark_pipeline.ipynb)

### What the notebook demonstrates

**1. DataFrame API and Spark SQL parity.** The 5 HCP-level features are computed two ways, once with `groupBy().agg()` + `F.max_by()` for top-company-per-NPI, once with a single Spark SQL query using `ROW_NUMBER() OVER (PARTITION BY ...)` window functions. Both produce 288,942 rows with identical values. Same query plan under the hood; the choice between APIs is team preference, not capability.

**2. Lazy evaluation visualized.** `.explain(mode="formatted")` prints the full physical query plan before execution, HashAggregate stages, hashpartitioning shuffles, BroadcastHashJoins, and AQE optimizations the engine selected at runtime. Spark optimizes the entire pipeline before running anything, which Pandas can't do because it executes line-by-line.

**3. Caching speedup.** Materializing the HCP DataFrame and re-counting yields a ~7× speedup on the cached version (1.6s → 0.225s) for this dataset. On multi-GB tables the speedup is typically 50–500×, the reason production Spark pipelines cache reusable intermediates aggressively.

**4. Cross-platform equivalence verified.** The PySpark output is row-level joined to the Pandas pipeline's output and compared HCP-by-HCP across all five features:

| Feature | Match |
|---|---|
| `payment_frequency` | 100.00% exact |
| `n_unique_states` | 100.00% exact |
| `avg_payment_size` | 100.00% at 1e-4 tolerance |
| `top_company_share` | 100.00% at 1e-4 tolerance |
| `total_payment_value` | 86.25% exact / 100% within floating-point precision |

The 13.75% of HCPs that don't match exactly on `total_payment_value` differ by sub-penny amounts, IEEE 754 floating-point addition isn't strictly associative, and PySpark sums the per-HCP payments in a different partition order than Pandas. Rounding to cents (the natural representation for dollar values) collapses all 288,942 rows to exact match. **The top 5 highest-paid HCPs are bit-for-bit identical** between platforms, confirming practical equivalence.

### Why a third implementation matters

The question this answers: *"What do you do when Pandas isn't enough?"* This notebook is the demonstrated answer, same logic, distributed execution, with the migration receipts. Each engineering decision (lazy plan inspection, partition sizing, caching, DataFrame-vs-SQL API choice) is exercised on real data with measurable outcomes.

---

## What I Learned

- **Right-skew breaks z-score.** On `total_payment_value`, z-score within specialty flagged 1.5% of HCPs, *fewer* than the 2.3% expected from a normal distribution. The standard deviation was inflated badly enough by the long tail that even genuine outliers fell below z=2. Switching to IQR caught **30,223 additional HCPs** that z-score missed.
- **Domain rules outperform pure statistics.** A naïve "flag everyone with `top_company_share > 0.7`" rule would have flagged 50%+ of the dataset because the median share is 1.0 (most physicians who receive payments only get them from one rep). Adding a $500 monetary floor to the concentration rule cut the flag rate from 73.7% to 17.7%, while the HIGH tier went from 4,979 to 4,819 HCPs.
- **Tiered triage matters.** Compliance teams can't review 50,000 flags. They can review ~5,000 HIGH-tier flags. The tier system isn't theoretical polish. It's the difference between a system that gets adopted and one that gets ignored.
- **Specialty-level structure is a finding, not a parameter.** Going in, I expected anomalies to be distributed across specialties. The data revealed that orthopedic surgery is structurally captured by four device manufacturers, a finding that wouldn't have surfaced without specialty-level grouping in the analysis.

### What I learned in version 2

- **A flat number can hide two large moves.** The brand's claims fell by 3,984. Taken in a fixed order, that was +404,498 from class growth and -418,889 from a falling share.
- **A perfect string match is not a perfect person match.** Exact name and state was wrong 43 times in 8,000, because two people in one state can share a name.
- **A tighter block is not free.** Adding the city removed most wrong matches and lost one true match in seven, because people are paid at one address and prescribe at another.
- **A limit needs history.** The limits I can defend best are the ones with five years of CMS totals behind them.
- **A monitor is proved by breaking the data.** A halved file stopped the job on my laptop and in Databricks before anything was built on it.

---

## Author

**Shrikant Sharma**. Data Scientist | Machine Learning, Generative AI, NLP | Python, SQL, AWS

- 🔗 [LinkedIn](https://www.linkedin.com/in/shrikant-sharma)
- 🔗 [Tableau Public](https://public.tableau.com/app/profile/shrikant.sharma)
- 🔗 [GitHub](https://github.com/Shrikant-Sharma)

---

## License

MIT. See [LICENSE](LICENSE).
