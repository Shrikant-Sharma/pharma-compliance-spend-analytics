"""
Step 9b. The job's tables against step 12's numbers, on the full data.

Reads the parquet tables the job wrote and compares them with results/prescribing_layer.json and
results/target_list.csv: one row for each prescriber and year, the volume tiers, the brand's share,
the target list, and the change with its parts. Claims are whole numbers, so their sums must agree
exactly. Mix and rate multiply by shares, so they must agree to a thousandth of a claim.

Usage:  python checks/job_against_pandas.py [--tables data/prescribing/tables]
Output: results/job_check.md
"""
import sys
from pathlib import Path

import pandas as pd

from common_checks import c, record, table

if __name__ == "__main__":
    folder = Path(sys.argv[sys.argv.index("--tables") + 1]) if "--tables" in sys.argv else c.DATA / "tables"
    r = c.read_json("prescribing_layer.json")
    read = lambda name: pd.read_parquet(folder / name)
    checks = []

    def same(what, pandas_value, spark_value, within=0.0):
        ok = abs(float(pandas_value) - float(spark_value)) <= within
        checks.append([what, f"{pandas_value:,.3f}".rstrip("0").rstrip("."), f"{spark_value:,.3f}".rstrip("0").rstrip("."), "same" if ok else "**DIFFERENT**"])

    silver = read("silver_prescribers")
    same("Prescriber-years in silver (2024 and 2023)", r["change"]["data_first"]["prescribers_2024"] + r["change"]["data_first"]["prescribers_2023"], len(silver))
    tiers = read("gold_volume_tiers").set_index("tier")
    for t in r["segments"]["tiers"]:
        same(f"Prescribers, {t['tier']}", t["prescribers"], tiers.loc[t["tier"], "prescribers"])
        same(f"Class claims, {t['tier']}", t["class_claims"], tiers.loc[t["tier"], "class_claims"])
    by_specialty = read("gold_share_by_specialty")
    same("Brand share, all prescribers (in millionths)", r["share"]["overall"] * 1e6, by_specialty["brand_claims"].sum() / by_specialty["class_claims"].sum() * 1e6, within=1e-3)
    targets = read("gold_target_list")
    mine = pd.read_csv(c.RESULTS / "target_list.csv", dtype={"Prscrbr_NPI": str})
    same("Prescribers on the target list", r["targets"]["prescribers"], len(targets))
    same("Target NPIs in one list and not the other", 0, len(set(targets["npi"]) ^ set(mine["Prscrbr_NPI"])))
    change = read("gold_brand_change").iloc[0]
    ch = r["change"]
    same("Brand claims, change 2023 to 2024", ch["change"], change["change"])
    same("Prescribers who left the file", ch["parts"]["prescribers_who_left_the_file"], change["prescribers_who_left_the_file"])
    same("Prescribers new to the file", ch["parts"]["prescribers_new_to_the_file"], change["prescribers_new_to_the_file"])
    same("Mix", ch["parts"]["mix_more_or_less_class_volume_at_last_years_share"], change["mix"], within=1e-3)
    same("Rate", ch["parts"]["rate_the_brands_share_for_each_prescriber"], change["rate"], within=1e-3)

    bad = [row for row in checks if row[-1] != "same"]
    shown = folder.resolve().relative_to(c.ROOT).as_posix() if folder.resolve().is_relative_to(c.ROOT) else folder.name
    md = ["# The job's tables against step 12", "", f"The Spark job's parquet tables in {shown}, against the pandas step's results.", ""]
    md += table(["What", "Step 12 (pandas)", "The job (Spark)", "Result"], checks)
    md += ["", f"{len(checks) - len(bad)} of {len(checks)} the same." + ("" if not bad else " The rows marked DIFFERENT need a cause before the run goes on.")]
    (c.RESULTS / "job_check.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md[2:]))
    record("job_against_pandas", not bad, f"The job's tables against step 12: {len(checks) - len(bad)} of {len(checks)} the same")
    if bad:
        raise SystemExit(f"{len(bad)} of the job's numbers differ from step 12.")
