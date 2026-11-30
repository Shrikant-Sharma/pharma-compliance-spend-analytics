"""
Step 8b. Plant one defect by hand and watch its monitor fail.

A copy of the 2024 prescribing extract is cut to its first half, as a download that stopped part
way would be. The fifteen monitors are measured on the copy with the same code as step 14. The
monitor on the change in prescribing rows must fail, and it must be one that stops the job.

The halved copy and the two untouched extracts go to data/prescribing/defect/. They are also the
three files for the Databricks run that must stop.

Usage:  python checks/plant_a_defect.py
Output: data/prescribing/defect/ (three extracts) and results/planted_defect.md
"""
import shutil

import pandas as pd

from common_checks import c, record, table
import monitors

EXPECTED = "prescribing_rows_change"


def show(value):
    return f"{value:,}" if isinstance(value, int) and not isinstance(value, bool) else f"{value:.1%}"


if __name__ == "__main__":
    out = c.DATA / "defect"
    out.mkdir(parents=True, exist_ok=True)
    now = pd.read_csv(c.DATA / "part_d_2024.csv.gz", dtype={"Prscrbr_NPI": str})
    before = pd.read_csv(c.DATA / "part_d_2023.csv.gz", dtype={"Prscrbr_NPI": str})
    payments = pd.read_csv(c.DATA / "class_payments_2024.csv.gz", dtype={"Covered_Recipient_NPI": str})
    physicians = pd.read_csv(c.PHYSICIANS, usecols=["Covered_Recipient_NPI"])["Covered_Recipient_NPI"].astype("Int64").astype(str)
    half = now.iloc[: len(now) // 2]
    half.to_csv(out / "part_d_2024.csv.gz", index=False)
    for name in ("part_d_2023.csv.gz", "class_payments_2024.csv.gz"):
        shutil.copyfile(c.DATA / name, out / name)

    config = monitors.load_config(c.ROOT)
    profile = c.read_json("class_payments_profile.json")
    full = {m["name"]: m["passed"] for m in monitors.judge(monitors.measure(now, before, payments, physicians, c.SETTINGS, profile), config)}
    judged = monitors.judge(monitors.measure(half, before, payments, physicians, c.SETTINGS, profile), config)
    rows = [[m["what"], "pass" if full[m["name"]] else "FAIL", show(m["value"]), "pass" if m["passed"] else "**FAIL**", m["on_failure"]] for m in judged]
    target = next(m for m in judged if m["name"] == EXPECTED)
    stops = [m["name"] for m in judged if not m["passed"] and m["on_failure"] == "stop"]
    ok = (not target["passed"]) and target["on_failure"] == "stop"
    md = ["# A planted defect", "", f"The 2024 prescribing extract was cut from {len(now):,} rows to its first {len(half):,}, in a copy, "
          "as a download that stopped part way would be. The monitors were measured on the copy with the same code as step 14.", ""]
    md += table(["Monitor", "On the real file", "Value on the halved copy", "Result", "On failure"], rows)
    md += ["", f"Monitors that fail and stop: {', '.join(stops) if stops else 'none'}.",
           f"The monitor this defect is for, {EXPECTED}: {'it fails and stops the job, as it should' if ok else 'it does NOT stop the job'}.", "",
           "The halved copy and the two untouched extracts are in data/prescribing/defect/, for the Databricks run that must stop."]
    (c.RESULTS / "planted_defect.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md[2:]))
    record("planted_defect", ok, f"Half the 2024 rows in a copy: {EXPECTED} {'fails and stops' if ok else 'does not stop'}")
    if not ok:
        raise SystemExit(f"The halved copy did not fail {EXPECTED} as a stop monitor. Check its limit and consequence in monitors.json.")
