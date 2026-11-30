"""
The options for decisions 1 and 2, measured on this run's data.

Decision 1: what each target rule would give. A rule is a class-volume floor (a percentile of
prescribers) and a ceiling on the brand's share, read as the largest share a prescriber could have.
Decision 2: what each name-match cut-off would give, from step 13's results.

Usage:  python checks/decision_options.py        after step 12 and step 13
Output: results/decision_options.md
"""
import numpy as np
import pandas as pd

from common_checks import c, table

FLOORS, CEILINGS = (50, 75, 90), (0.15, 0.20, 0.25)

if __name__ == "__main__":
    p = pd.read_csv(c.DATA / "prescribers_2024.csv.gz", dtype={"Prscrbr_NPI": str})
    total_claims, overall = p["class_claims"].sum(), p["brand_claims"].sum() / p["class_claims"].sum()
    rule = c.SETTINGS["target_rule"]
    rows = []
    for floor_pct in FLOORS:
        floor = float(np.percentile(p["class_claims"], floor_pct))
        for ceiling in CEILINGS:
            t = p[(p["class_claims"] >= floor) & (p["brand_share_at_most"] <= ceiling)]
            mark = " (in settings.json now)" if (floor_pct, ceiling) == (rule["class_volume_at_least_percentile"], rule["brand_share_at_most"]) else ""
            rows.append([f"{floor_pct}th percentile ({floor:,.0f} claims), share at most {ceiling:.0%}{mark}", f"{len(t):,}", f"{len(t) / len(p):.1%}",
                         f"{t['class_claims'].sum() / total_claims:.1%}", f"{t['brand_claims'].sum() / t['class_claims'].sum():.1%}",
                         f"{(~t['brand_row_present']).sum():,}", f"{t['class_claims'].median():,.0f}"])
    md = ["# The options for decisions 1 and 2, on this run's data", "",
          f"## Decision 1: the target rule", "", f"{len(p):,} prescribers of the class in 2024. The brand's share of all their class claims: {overall:.1%}.", ""]
    md += table(["Rule", "Prescribers", "Of all", "Of class claims", "Their brand share", "No brand row", "Median class claims"], rows)
    m = c.read_json("name_matching.json")
    e = m["exact_name_and_state"]
    rows = [["Exact cleaned name and state", f"{e['matches_made']:,}", f"{e['right']:,}", f"{e['wrong']:,}", f"{e['precision']:.1%}", f"{e['recall']:.1%}"]]
    rows += [[f"Similarity at least {r['cut_off']:.2f}", f"{r['matches_made']:,}", f"{r['right']:,}", f"{r['wrong']:,}", f"{r['precision']:.1%}", f"{r['recall']:.1%}"] for r in m["by_cut_off"]]
    md += ["", "## Decision 2: the name-match cut-off", "", f"{m['recipients_sampled']:,} recipients, {m['really_in_the_prescriber_file']:,} of them truly in the prescriber file.", ""]
    md += table(["Rule", "Matches made", "Right", "Wrong", "Precision", "Recall"], rows)
    (c.RESULTS / "decision_options.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
