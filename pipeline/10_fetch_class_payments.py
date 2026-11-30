"""
Step 10. Pull the payments that name a drug of the class out of the full 2024 Open Payments file.

The full file is about 15 million rows and several gigabytes. It is read as a stream and never
saved: each row is looked at once, and only rows that name one of the class's products are kept.
The notebooks work on a 10% sample of rows. This step reads every row, so a physician's payments
for these products are complete.

Usage:  python pipeline/10_fetch_class_payments.py        10 to 20 minutes, depending on the connection
Output: data/prescribing/class_payments_2024.csv.gz and results/class_payments_profile.json
"""
import csv
import gzip
import io
import sys
import time
import urllib.request
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import common as c

KEEP = ["Record_ID", "Covered_Recipient_Type", "Covered_Recipient_NPI", "Covered_Recipient_First_Name", "Covered_Recipient_Last_Name",
        "Recipient_City", "Recipient_State", "Covered_Recipient_Specialty_1", "Applicable_Manufacturer_or_Applicable_GPO_Making_Payment_Name",
        "Total_Amount_of_Payment_USDollars", "Date_of_Payment", "Nature_of_Payment_or_Transfer_of_Value"]
PRODUCT_FIELDS = [f"Name_of_Drug_or_Biological_or_Device_or_Medical_Supply_{i}" for i in range(1, 6)]

if __name__ == "__main__":
    products = set(c.CLASS["payment_product_names"])
    c.DATA.mkdir(parents=True, exist_ok=True)
    out_path = c.DATA / "class_payments_2024.csv.gz"
    started, rows, kept, by_type, by_product = time.time(), 0, 0, Counter(), Counter()
    with urllib.request.urlopen(c.PAYMENTS_2024, timeout=120) as response, gzip.open(out_path, "wt", newline="", encoding="utf-8") as out:
        reader = csv.reader(io.TextIOWrapper(response, encoding="utf-8", errors="replace", newline=""))
        header = next(reader)
        at = {name: header.index(name) for name in KEEP + PRODUCT_FIELDS}
        writer = csv.writer(out)
        writer.writerow(KEEP + ["products", "products_named_on_the_record"])
        for row in reader:
            rows += 1
            by_type[row[at["Covered_Recipient_Type"]]] += 1
            named = [row[at[f]].strip().upper() for f in PRODUCT_FIELDS if row[at[f]].strip()]
            hit = sorted(products.intersection(named))
            if hit:
                kept += 1
                for p in hit:
                    by_product[p] += 1
                writer.writerow([row[at[k]] for k in KEEP] + ["|".join(hit), len(named)])
            if rows % 2_000_000 == 0:
                print(f"  {rows:,} rows read, {kept:,} kept, {time.time() - started:.0f} seconds", flush=True)
    c.save_json("class_payments_profile.json", {"source": c.PAYMENTS_2024, "rows_in_the_full_file": rows, "rows_by_recipient_type": dict(by_type),
                                                "rows_naming_a_product_of_the_class": kept, "rows_by_product": dict(by_product),
                                                "seconds": round(time.time() - started)})
    print(f"{rows:,} rows read, {kept:,} name a product of the class: {dict(by_product)}")
