"""
The summary: my run's numbers beside the build's, each marked same or different.

Every number in the result files of steps 10 to 14 is read as a parsed number and compared with the
build of November 23, 2026, kept in data/prescribing/reference_build_2026-11-23. Line endings, the
order of keys and the order of rows do not matter. A number counts as the same when it agrees to
nine significant digits: a smaller difference is the last bit of floating-point arithmetic on
another machine, far below any digit the README shows.

Usage:  python checks/run_summary.py
Output: results/RUN_SUMMARY.md and results/run_comparison.csv (every number, one line each).
        Once a decision has changed settings.json or monitors.json, results/RUN_SUMMARY_after_decisions.md
        instead, so the first summary stays as the record of the reproduction.
"""
import csv
import datetime
import json
import math
import os
import platform
import subprocess
import urllib.request

import pandas as pd

from common_checks import REFERENCE, STATUS, c, table

FILES = ["class_payments_profile.json", "prescribing_profile.json", "prescribing_layer.json", "name_matching.json", "monitors.json"]
SKIP = {("class_payments_profile.json", "seconds")}                    # how long the stream took, not a result
ID_KEYS = ("name", "tier", "group", "specialty", "state", "paid", "Nature_of_Payment_or_Transfer_of_Value", "cut_off")
HIGH, LOW, NONE, OVER = "High (top 10%)", "Low (bottom 50%)", "No payment naming the brand", "Over $1,000"
HEADLINE = [
    ("Payment rows read from the full 2024 file", "class_payments_profile.json", "rows_in_the_full_file", "int"),
    ("Payment rows naming a product of the class", "class_payments_profile.json", "rows_naming_a_product_of_the_class", "int"),
    ("Payment rows naming Xarelto", "class_payments_profile.json", "rows_by_product.XARELTO", "int"),
    ("Prescribing rows, 2024", "prescribing_profile.json", "years.2024.rows", "int"),
    ("Prescribing rows, 2023", "prescribing_profile.json", "years.2023.rows", "int"),
    ("Prescribers of the class, 2024", "prescribing_profile.json", "years.2024.prescribers", "int"),
    ("Class claims, 2024", "prescribing_profile.json", "years.2024.claims", "int"),
    ("Class claims, 2023", "prescribing_profile.json", "years.2023.claims", "int"),
    ("Project physicians found among the class's prescribers", "prescribing_layer.json", "join.found_among_class_prescribers", "int"),
    ("... as a share of the project's 288,942", "prescribing_layer.json", "join.share_found", "pct"),
    ("Class prescribers who are in the project", "prescribing_layer.json", "join.share_of_class_prescribers_in_the_project", "pct"),
    ("Class claims those prescribers hold", "prescribing_layer.json", "join.share_of_class_claims_held_by_matched_prescribers", "pct"),
    ("Class prescribers who are NPs or PAs", "prescribing_layer.json", "join.class_prescribers_who_are_nurse_practitioners_or_physician_assistants", "int"),
    ("High tier: prescribers", "prescribing_layer.json", f"segments.tiers[{HIGH}].prescribers", "int"),
    ("High tier: fewest class claims", "prescribing_layer.json", f"segments.tiers[{HIGH}].least", "int"),
    ("High tier: share of class claims", "prescribing_layer.json", f"segments.tiers[{HIGH}].share_of_class_claims", "pct"),
    ("Low tier: brand share", "prescribing_layer.json", f"segments.tiers[{LOW}].brand_share", "pct"),
    ("Target rule: class claims floor", "prescribing_layer.json", "targets.class_claims_floor", "int"),
    ("Target list: prescribers", "prescribing_layer.json", "targets.prescribers", "int"),
    ("Target list: share of all prescribers", "prescribing_layer.json", "targets.share_of_all_prescribers", "pct"),
    ("Target list: share of class claims", "prescribing_layer.json", "targets.share_of_class_claims", "pct"),
    ("Target list: brand share", "prescribing_layer.json", "targets.their_brand_share", "pct"),
    ("Target list: no brand row", "prescribing_layer.json", "targets.with_no_brand_row", "int"),
    ("Brand share of the class, 2024", "prescribing_layer.json", "share.overall", "pct"),
    ("Brand claims, 2023", "prescribing_layer.json", "change.brand_claims_before", "int"),
    ("Brand claims, 2024", "prescribing_layer.json", "change.brand_claims_after", "int"),
    ("Change: prescribers who left the file", "prescribing_layer.json", "change.parts.prescribers_who_left_the_file", "int"),
    ("Change: prescribers new to the file", "prescribing_layer.json", "change.parts.prescribers_new_to_the_file", "int"),
    ("Change: mix", "prescribing_layer.json", "change.parts.mix_more_or_less_class_volume_at_last_years_share", "int"),
    ("Change: rate", "prescribing_layer.json", "change.parts.rate_the_brands_share_for_each_prescriber", "int"),
    ("Change: total", "prescribing_layer.json", "change.change", "int"),
    ("Prescribers in both years", "prescribing_layer.json", "change.prescribers.in_both_years", "int"),
    ("Payment records naming the brand", "prescribing_layer.json", "payments.records_naming_the_brand", "int"),
    ("Their dollars", "prescribing_layer.json", "payments.dollars", "usd"),
    ("Their median", "prescribing_layer.json", "payments.median_payment", "cents"),
    ("Paid recipients found among the prescribers", "prescribing_layer.json", "payments.share_of_recipients_found", "pct"),
    ("Brand share, no payment naming the brand", "prescribing_layer.json", f"payments.beside_prescribing[{NONE}].brand_share", "pct"),
    ("Brand share, paid over $1,000", "prescribing_layer.json", f"payments.beside_prescribing[{OVER}].brand_share", "pct"),
    ("Prescribers paid over $1,000", "prescribing_layer.json", f"payments.beside_prescribing[{OVER}].prescribers", "int"),
    ("Recipients truly in the prescriber file (of 8,000)", "name_matching.json", "really_in_the_prescriber_file", "int"),
    ("Exact matching: precision", "name_matching.json", "exact_name_and_state.precision", "pct"),
    ("Exact matching: recall", "name_matching.json", "exact_name_and_state.recall", "pct"),
    ("Exact matching: wrong matches", "name_matching.json", "exact_name_and_state.wrong", "int"),
    ("At 0.92: precision", "name_matching.json", "by_cut_off[0.92].precision", "pct"),
    ("At 0.92: recall", "name_matching.json", "by_cut_off[0.92].recall", "pct"),
    ("At 0.92: wrong matches", "name_matching.json", "by_cut_off[0.92].wrong", "int"),
    ("At 0.90: wrong matches", "name_matching.json", "by_cut_off[0.9].wrong", "int"),
    ("Monitor: last name agrees", "monitors.json", "[last_name_agreement].value", "pct"),
    ("Monitor: state agrees", "monitors.json", "[state_agreement].value", "pct"),
    ("Monitor: specialty group agrees", "monitors.json", "[specialty_agreement].value", "pct"),
    ("Monitor: hidden patient counts", "monitors.json", "[patient_count_hidden_share].value", "pct"),
]


def label(item):
    parts = [str(item[k]) for k in ID_KEYS if k in item]
    return " / ".join(parts) if parts else None


def flatten(value, path=""):
    if isinstance(value, dict):
        for k, v in value.items():
            yield from flatten(v, f"{path}.{k}" if path else str(k))
    elif isinstance(value, list):
        for i, v in enumerate(value):
            key = label(v) if isinstance(v, dict) else None
            yield from flatten(v, f"{path}[{key if key is not None else i}]")
    else:
        yield path, value


def is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def same(a, b):
    if is_number(a) and is_number(b):
        return (a != a and b != b) or math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12)
    return a == b


def shown(v, how):
    if not is_number(v):
        return str(v)
    return {"int": f"{v:,.0f}", "pct": f"{v:.1%}", "usd": f"${v:,.0f}", "cents": f"${v:,.2f}"}.get(how, f"{v:,.4g}")


def machine():
    name = platform.processor()
    if platform.system() == "Windows":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
                name = winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()
        except OSError:
            pass
    return f"{platform.system()} {platform.release()} ({platform.version()}), {name}, {os.cpu_count()} threads"


def java():
    try:
        done = subprocess.run(["java", "-version"], capture_output=True, text=True, timeout=60)
        return next((l for l in (done.stderr + done.stdout).splitlines() if "version" in l), "unknown").strip()
    except Exception:                                              # noqa: BLE001
        return "not found"


def last_modified(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=30) as reply:
            return reply.headers.get("Last-Modified", "not given")
    except Exception as e:                                         # noqa: BLE001
        return f"not read ({type(e).__name__})"


def versions():
    import numpy, pyarrow, pyspark, pytest                         # noqa: E401
    return (f"Python {platform.python_version()}, numpy {numpy.__version__}, pandas {pd.__version__}, pyarrow {pyarrow.__version__}, "
            f"pyspark {pyspark.__version__}, pytest {pytest.__version__}, Java {java()}")


def read(folder, name):
    return json.loads((folder / name).read_text(encoding="utf-8"))


if __name__ == "__main__":
    if not REFERENCE.exists():
        raise SystemExit(f"The build's results are not in {REFERENCE}. Unzip results/* from payments_upgrade.zip there, and settings.json and monitors.json into its config folder.")
    changed = [n for n in ("settings.json", "monitors.json") if (REFERENCE / "config" / n).exists() and
               json.loads((REFERENCE / "config" / n).read_text(encoding="utf-8")) != json.loads((c.ROOT / n).read_text(encoding="utf-8"))]
    lines, per_file, values = [], [], {}
    for name in FILES:
        build, mine = dict(flatten(read(REFERENCE, name))), dict(flatten(read(c.RESULTS, name)))
        counted = {"numbers": 0, "same": 0, "text": 0, "text_same": 0}
        for path in sorted(set(build) | set(mine)):
            if (name, path) in SKIP:
                continue
            a, b = build.get(path, "(not in the build)"), mine.get(path, "(not in my run)")
            ok = same(a, b)
            kind = "numbers" if is_number(a) or is_number(b) else "text"
            counted[kind] += 1
            counted["same" if kind == "numbers" else "text_same"] += ok
            values[(name, path)] = (a, b, ok)
            lines.append([name, path, a, b, "same" if ok else "different"])
        per_file.append([name, f"{counted['same']:,} of {counted['numbers']:,}", f"{counted['text_same']:,} of {counted['text']:,}"])

    tb, tm = (pd.read_csv(folder / "target_list.csv", dtype={"Prscrbr_NPI": str}).set_index("Prscrbr_NPI") for folder in (REFERENCE, c.RESULTS))
    common = tb.index.intersection(tm.index)
    cells = tb.loc[common].astype(str).ne(tm.loc[common, tb.columns].astype(str)).to_numpy().sum() if len(common) else 0
    target_same = len(tb) == len(tm) == len(common) and cells == 0
    per_file.append(["target_list.csv", f"{len(common) * tb.shape[1] - cells:,} of {len(common) * tb.shape[1]:,} cells",
                     f"{len(tm):,} rows in my run, {len(tb):,} in the build, {len(common):,} NPIs in both"])

    numbers = [v for k, v in values.items() if is_number(v[0]) or is_number(v[1])]
    n_same = sum(ok for _, _, ok in numbers)
    today = datetime.date.today().isoformat()
    title = "Run summary" + (" after my decisions" if changed else "")
    md = [f"# {title}: my numbers beside the build's", "",
          f"My run of {today}, on {machine()}.", "", f"Packages: {versions()}.", "",
          f"Sources: the 2024 Open Payments general payments file ({c.PAYMENTS_2024.rsplit('/', 1)[-1]}, last modified {last_modified(c.PAYMENTS_2024)}), "
          f"and CMS's Medicare Part D Prescribers by Provider and Drug, data years 2024 and 2023, through its data service.", "",
          "The reference is the build of November 23, 2026, on Linux with Python 3.13, the same pinned packages, and the same two publications. "
          "Numbers are compared as parsed values, not as bytes, and count as the same when they agree to nine significant digits.", ""]
    if changed:
        md += [f"Settings changed since the build: {', '.join(changed)}. Numbers that depend on them differ by design. "
               "RUN_SUMMARY.md keeps the comparison made with the build's settings.", ""]
    md += [f"**{n_same:,} of {len(numbers):,} numbers are the same as the build's. "
           f"The target list: {'the same 47,214 rows and values' if target_same and len(tm) == 47214 else ('the same rows and values' if target_same else 'DIFFERENT, see below')}.**", "",
           "## The numbers that matter", ""]
    rows = []
    for text, name, path, how in HEADLINE:
        a, b, ok = values.get((name, path), ("(missing)", "(missing)", False))
        rows.append([text, shown(a, how), shown(b, how), "same" if ok else "**different**"])
    md += table(["What", "The build, Nov 23", f"My run, {today}", "Result"], rows)
    md += ["", "## Every number, by file", ""] + table(["File", "Numbers the same", "Text the same"], per_file)
    diffs = [l for l in lines if l[-1] != "same"]
    md += ["", "## What differs", ""]
    if diffs:
        md += table(["File", "Where", "The build", "My run"], [[f, p, a, b] for f, p, a, b, _ in diffs[:200]])
        md += [""] + ([f"And {len(diffs) - 200} more in results/run_comparison.csv."] if len(diffs) > 200 else [])
    else:
        md += ["Nothing. Every number and every text field is the same as the build's."]
    if not target_same:
        md += ["", f"The target list: {len(tm):,} rows in my run, {len(tb):,} in the build, {len(common):,} NPIs in both, {cells:,} cells that differ."]
    status = json.loads(STATUS.read_text(encoding="utf-8")) if STATUS.exists() else {}
    md += ["", "## The run's checks", ""] + (table(["Check", "Result"], [[v["what"], "pass" if v["passed"] else "**FAIL**"] for v in status.values()]) if status else ["None recorded."])
    md += ["", "Every line is in results/run_comparison.csv. The run's own output is results/run_log.txt."]
    out = c.RESULTS / ("RUN_SUMMARY_after_decisions.md" if changed else "RUN_SUMMARY.md")
    out.write_text("\n".join(md) + "\n", encoding="utf-8")
    with open(c.RESULTS / "run_comparison.csv", "w", newline="", encoding="utf-8") as h:
        w = csv.writer(h)
        w.writerow(["file", "where", "build", "my_run", "result"])
        w.writerows(lines)
    print("\n".join(md))
