"""
Step 11. Download the public Medicare Part D prescribing data for the drug class, 2024 and 2023.

The file is "Medicare Part D Prescribers, by Provider and Drug": one row for each prescriber
(NPI) and drug. A year holds about 28 million rows. A drug is named by brand and generic name
only, so the class is the list of generic names in settings.json, and CMS's data service is
asked for those names alone. Nothing else is downloaded.

Usage:  python pipeline/11_fetch_prescribing.py           about 5 minutes
Output: data/prescribing/part_d_2024.csv.gz, part_d_2023.csv.gz and results/prescribing_profile.json
"""
import json
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import common as c

PAGE = 5000
NUMBERS = ["Tot_Clms", "Tot_30day_Fills", "Tot_Day_Suply", "Tot_Drug_Cst", "Tot_Benes", "GE65_Tot_Clms"]


def get(url, tries=5):
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=120) as reply:
                return json.loads(reply.read())
        except Exception:
            if attempt == tries - 1:
                raise
            time.sleep(5 * (attempt + 1))


def page(year, generic, offset):
    query = urllib.parse.urlencode({"filter[Gnrc_Name]": generic, "size": PAGE, "offset": offset})
    return get(f"{c.PART_D[year]}?{query}")


def fetch(year, generic):
    total = get(f"{c.PART_D[year]}/stats?" + urllib.parse.urlencode({"filter[Gnrc_Name]": generic}))["found_rows"]
    with ThreadPoolExecutor(4) as pool:
        pages = list(pool.map(lambda offset: page(year, generic, offset), range(0, total, PAGE)))
    rows = [row for p in pages for row in p]
    assert len(rows) == total, (year, generic, len(rows), total)
    print(f"  {year} {generic}: {total:,} rows", flush=True)
    return rows


if __name__ == "__main__":
    c.DATA.mkdir(parents=True, exist_ok=True)
    profile = {"source": c.PART_D_PAGE, "class": c.CLASS["name"], "years": {}}
    for year in (2024, 2023):
        frame = pd.DataFrame([row for generic in c.CLASS["generic_names"] for row in fetch(year, generic)])
        for name in NUMBERS:
            frame[name] = pd.to_numeric(frame[name], errors="coerce")
        frame.to_csv(c.DATA / f"part_d_{year}.csv.gz", index=False)
        profile["years"][year] = {"rows": int(len(frame)), "prescribers": int(frame["Prscrbr_NPI"].nunique()), "claims": float(frame["Tot_Clms"].sum()),
                                  "drug_cost": float(frame["Tot_Drug_Cst"].sum()),
                                  "rows_by_generic_name": frame["Gnrc_Name"].value_counts().to_dict(),
                                  "claims_by_brand_name": frame.groupby("Brnd_Name")["Tot_Clms"].sum().sort_values(ascending=False).to_dict(),
                                  "rows_with_the_patient_count_hidden": int(frame["Tot_Benes"].isna().sum())}
    c.save_json("prescribing_profile.json", profile)
    print(json.dumps({y: {k: v for k, v in p.items() if k in ("rows", "prescribers", "claims")} for y, p in profile["years"].items()}))
