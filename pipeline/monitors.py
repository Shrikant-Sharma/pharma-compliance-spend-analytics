"""
Data-quality monitors for the two public files and the joins between them.

Each function returns one number. monitors.json holds the limit, the owner and what a failure does.
"""
import json
from pathlib import Path

import pandas as pd

import names

# A specialty as Open Payments writes it (a taxonomy string) and as Part D writes it, brought to one coarse group.
PAYMENT_WORDS = [("Cardiovascular Disease", "Cardiology"), ("Cardiology", "Cardiology"), ("Cardiac Electrophysiology", "Cardiology"), ("Heart Failure", "Cardiology"),
                 ("Hematology", "Hematology and oncology"), ("Oncology", "Hematology and oncology"), ("Family Medicine", "Family practice"),
                 ("Nurse Practitioner", "Nurse practitioner"), ("Physician Assistant", "Physician assistant"), ("Internal Medicine", "Internal medicine")]
PART_D_GROUPS = {"Cardiology": "Cardiology", "Interventional Cardiology": "Cardiology", "Clinical Cardiac Electrophysiology": "Cardiology",
                 "Advanced Heart Failure and Transplant Cardiology": "Cardiology", "Hematology-Oncology": "Hematology and oncology", "Hematology": "Hematology and oncology",
                 "Medical Oncology": "Hematology and oncology", "Family Practice": "Family practice", "Nurse Practitioner": "Nurse practitioner",
                 "Physician Assistant": "Physician assistant", "Internal Medicine": "Internal medicine"}


def payment_group(specialty):
    text = str(specialty)
    for word, group in PAYMENT_WORDS:                       # the most specific words come first: a cardiologist's string also says "Internal Medicine"
        if word in text:
            return group
    return None


def measure(part_d_now, part_d_before, payments, physicians, settings, payments_profile):
    """Every monitor's value, from the frames the pipeline already holds."""
    brand, listed = settings["brand"], {b.upper() for b in settings["drug_class"]["payment_product_names"]}
    keys = ["Prscrbr_NPI", "Brnd_Name", "Gnrc_Name"]
    brand_now = part_d_now.loc[part_d_now["Brnd_Name"] == brand["prescribing_brand_name"], "Tot_Clms"].sum()
    brand_before = part_d_before.loc[part_d_before["Brnd_Name"] == brand["prescribing_brand_name"], "Tot_Clms"].sum()
    prescriber_ids = set(part_d_now["Prscrbr_NPI"])
    pay = payments.copy()
    pay["npi"] = pay["Covered_Recipient_NPI"].astype(str).str.replace(r"\.0$", "", regex=True).where(pay["Covered_Recipient_NPI"].notna())
    paid = pay[pay["products"].str.contains(brand["payment_product_name"], na=False)].dropna(subset=["npi"]).drop_duplicates("npi")
    both = paid.merge(part_d_now.drop_duplicates("Prscrbr_NPI"), left_on="npi", right_on="Prscrbr_NPI")
    groups = pd.DataFrame({"a": both["Covered_Recipient_Specialty_1"].map(payment_group), "b": both["Prscrbr_Type"].map(PART_D_GROUPS)}).dropna()
    return {
        "payments_rows_read": payments_profile["rows_in_the_full_file"],
        "class_payment_rows_without_npi": float(pay["npi"].isna().mean()),
        "prescribing_rows_change": len(part_d_now) / len(part_d_before) - 1,
        "duplicate_prescriber_drug_rows": int(part_d_now.duplicated(keys).sum() + part_d_before.duplicated(keys).sum()),
        "npi_not_ten_digits": int((~part_d_now["Prscrbr_NPI"].astype(str).str.fullmatch(r"\d{10}")).sum()),
        "rows_under_the_publication_floor": int((part_d_now["Tot_Clms"] <= 10).sum()),
        "patient_count_hidden_share": float(part_d_now["Tot_Benes"].isna().mean()),
        "brand_names_not_in_settings": int(len({str(b).upper() for b in part_d_now["Brnd_Name"].unique()} - listed)),
        "class_claims_change": float(part_d_now["Tot_Clms"].sum() / part_d_before["Tot_Clms"].sum() - 1),
        "brand_claims_change": float(brand_now / brand_before - 1),
        "paid_recipients_found_among_prescribers": float(paid["npi"].isin(prescriber_ids).mean()),
        "project_physicians_found_among_prescribers": float(physicians.isin(prescriber_ids).mean()),
        "last_name_agreement": float((both["Covered_Recipient_Last_Name"].map(names.clean) == both["Prscrbr_Last_Org_Name"].map(names.clean)).mean()),
        "state_agreement": float((both["Recipient_State"] == both["Prscrbr_State_Abrvtn"]).mean()),
        "specialty_agreement": float((groups["a"] == groups["b"]).mean()),
    }


def judge(values, config):
    """Each monitor with its value, its limit and pass or fail. A missing value fails."""
    out = []
    for m in config["monitors"]:
        value = values.get(m["name"])
        ok = value is not None and value == value and ("min" not in m or value >= m["min"]) and ("max" not in m or value <= m["max"])
        out.append({**m, "value": value, "passed": bool(ok)})
    return out


def load_config(root):
    return json.loads((Path(root) / "monitors.json").read_text(encoding="utf-8"))
