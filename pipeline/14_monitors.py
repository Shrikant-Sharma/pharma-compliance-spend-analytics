"""
Step 14. Run the data-quality monitors and say which pass.

Fifteen monitors watch the two public files and the joins between them: row counts against last
year, duplicate keys, malformed identifiers, the publication floor, hidden counts, and whether
the same person carries the same name, state and specialty in both files. Each has a limit, an
owner and what a failure does, in monitors.json. A failed "stop" monitor ends this script with
exit code 1, which is what holds the Databricks job's tables back.

Usage:  python pipeline/14_monitors.py
Output: results/monitors.json, results/monitors.md
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import common as c
import monitors


def show(value):
    return f"{value:,}" if isinstance(value, int) and not isinstance(value, bool) else f"{value:.1%}"


def limit(m):
    parts = ([f"at least {show(m['min'])}"] if "min" in m else []) + ([f"at most {show(m['max'])}"] if "max" in m else [])
    return ", ".join(parts)


if __name__ == "__main__":
    now, before = (pd.read_csv(c.DATA / f"part_d_{y}.csv.gz", dtype={"Prscrbr_NPI": str}) for y in (2024, 2023))
    payments = pd.read_csv(c.DATA / "class_payments_2024.csv.gz", dtype={"Covered_Recipient_NPI": str})
    physicians = pd.read_csv(c.PHYSICIANS, usecols=["Covered_Recipient_NPI"])["Covered_Recipient_NPI"].astype("Int64").astype(str)
    values = monitors.measure(now, before, payments, physicians, c.SETTINGS, c.read_json("class_payments_profile.json"))
    judged = monitors.judge(values, monitors.load_config(c.ROOT))
    c.save_json("monitors.json", judged)
    md = ["# Data-quality monitors", "", "| Monitor | Value | Limit | Result | On failure | Owner |", "|---|---|---|---|---|---|"]
    for m in judged:
        md.append(f"| {m['what']} | {show(m['value'])} | {limit(m)} | {'pass' if m['passed'] else 'FAIL'} | {m['on_failure']} | {m['owner']} |")
    (c.RESULTS / "monitors.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md[2:]))
    stops = [m["name"] for m in judged if not m["passed"] and m["on_failure"] == "stop"]
    if stops:
        raise SystemExit(f"Stopped by: {', '.join(stops)}")
