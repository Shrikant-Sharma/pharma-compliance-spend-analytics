"""
Step 12. The prescribing layer: who prescribes the class, where the brand stands, what changed
in a year, and payments beside prescribing.

Everything is public Medicare Part D prescribing data and public Open Payments data. Five parts:

  1. join       this project's physicians matched to the class's prescribers by NPI, with the match rate
  2. segments   prescribers by class volume and specialty, and a target list from the rule in settings.json
  3. share      the brand's share of the class by specialty and by state
  4. change     the year-over-year change in the brand's claims, taken in a fixed order:
                the data first, then the mix of prescribers, then the rate for each prescriber
  5. payments   payments that name the brand beside prescribing of the brand. No causal claim is made

One rule of the file shapes all of it: a prescriber and drug with 10 or fewer claims is left out.
So a prescriber with no row for the brand wrote between 0 and 10 claims for it, not zero.

Usage:  python pipeline/12_prescribing_layer.py
Output: results/prescribing_layer.json, results/prescribing_layer.md, results/target_list.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import common as c

GROUPS = {"Cardiology": "Cardiology", "Interventional Cardiology": "Cardiology", "Clinical Cardiac Electrophysiology": "Cardiology",
          "Advanced Heart Failure and Transplant Cardiology": "Cardiology", "Internal Medicine": "Internal medicine", "Family Practice": "Family practice",
          "Nurse Practitioner": "Nurse practitioner", "Physician Assistant": "Physician assistant", "Hematology-Oncology": "Hematology and oncology",
          "Hematology": "Hematology and oncology", "Medical Oncology": "Hematology and oncology"}


def prescribers(frame):
    """One row for each prescriber: class claims, brand claims, and where the brand's share stands."""
    brand = frame["Brnd_Name"] == c.BRAND["prescribing_brand_name"]
    out = frame.groupby("Prscrbr_NPI").agg(specialty=("Prscrbr_Type", "first"), state=("Prscrbr_State_Abrvtn", "first"),
                                           last_name=("Prscrbr_Last_Org_Name", "first"), first_name=("Prscrbr_First_Name", "first"),
                                           city=("Prscrbr_City", "first"), class_claims=("Tot_Clms", "sum"), class_cost=("Tot_Drug_Cst", "sum"))
    out["brand_claims"] = frame[brand].groupby("Prscrbr_NPI")["Tot_Clms"].sum().reindex(out.index).fillna(0)
    out["brand_row_present"] = out["brand_claims"] > 0
    out["brand_share"] = out["brand_claims"] / out["class_claims"]
    out["brand_share_at_most"] = np.where(out["brand_row_present"], out["brand_share"], 10 / (out["class_claims"] + 10))   # the hidden row holds 0 to 10 claims
    out["group"] = out["specialty"].map(GROUPS).fillna("All other")
    return out


def volume_tier(claims):
    """High: more class claims than 90% of prescribers. Middle: more than half of them. Prescribers with equal claims share a tier."""
    ordered = np.sort(claims.to_numpy())
    q90, q50 = (ordered[int(np.ceil(share * len(ordered))) - 1] for share in (0.9, 0.5))     # the same definition Spark uses in the job
    return pd.Series(np.select([claims > q90, claims > q50], ["High (top 10%)", "Middle (next 40%)"], "Low (bottom 50%)"), index=claims.index)


def change_in_order(p0, p1):
    """Brand claims, last year to this year, split so the parts add up exactly."""
    both = p0.index.intersection(p1.index)
    v0, v1 = p0.loc[both, "class_claims"], p1.loc[both, "class_claims"]
    s0, s1 = p0.loc[both, "brand_share"], p1.loc[both, "brand_share"]
    left, new = p0.index.difference(p1.index), p1.index.difference(p0.index)
    parts = {"prescribers_who_left_the_file": -float(p0.loc[left, "brand_claims"].sum()), "prescribers_new_to_the_file": float(p1.loc[new, "brand_claims"].sum()),
             "mix_more_or_less_class_volume_at_last_years_share": float(((v1 - v0) * s0).sum()),
             "rate_the_brands_share_for_each_prescriber": float((v1 * (s1 - s0)).sum())}
    total = float(p1["brand_claims"].sum() - p0["brand_claims"].sum())
    assert abs(sum(parts.values()) - total) < 1e-6 * max(1.0, abs(total)) + 1e-3
    return {"brand_claims_before": float(p0["brand_claims"].sum()), "brand_claims_after": float(p1["brand_claims"].sum()), "change": total, "parts": parts,
            "prescribers": {"in_both_years": int(len(both)), "left": int(len(left)), "new": int(len(new))},
            "class_claims_before": float(p0["class_claims"].sum()), "class_claims_after": float(p1["class_claims"].sum())}


if __name__ == "__main__":
    d24, d23 = pd.read_csv(c.DATA / "part_d_2024.csv.gz", dtype={"Prscrbr_NPI": str}), pd.read_csv(c.DATA / "part_d_2023.csv.gz", dtype={"Prscrbr_NPI": str})
    p24, p23 = prescribers(d24), prescribers(d23)
    report = {"class": c.CLASS["name"], "brand": c.BRAND["prescribing_brand_name"]}

    # 1. the join
    ours = pd.read_csv(c.PHYSICIANS, usecols=["Covered_Recipient_NPI", "specialty", "primary_state", "risk_tier"])
    ours["npi"] = ours["Covered_Recipient_NPI"].astype("Int64").astype(str)
    matched = ours["npi"].isin(p24.index)
    physicians_in_part_d = ~p24["specialty"].isin(["Nurse Practitioner", "Physician Assistant"])
    report["join"] = {"project_physicians": int(len(ours)), "found_among_class_prescribers": int(matched.sum()), "share_found": float(matched.mean()),
                      "class_prescribers": int(len(p24)), "of_them_in_the_project": int(p24.index.isin(ours["npi"]).sum()),
                      "share_of_class_prescribers_in_the_project": float(p24.index.isin(ours["npi"]).mean()),
                      "class_prescribers_who_are_nurse_practitioners_or_physician_assistants": int((~physicians_in_part_d).sum()),
                      "share_of_class_claims_held_by_matched_prescribers": float(p24.loc[p24.index.isin(ours["npi"]), "class_claims"].sum() / p24["class_claims"].sum()),
                      "share_found_by_risk_tier": ours.groupby("risk_tier")["npi"].apply(lambda s: float(s.isin(p24.index).mean())).to_dict()}

    # 2. segments and the target list
    p24["tier"] = volume_tier(p24["class_claims"])
    seg = p24.groupby(["tier", "group"]).agg(prescribers=("class_claims", "size"), class_claims=("class_claims", "sum"), brand_claims=("brand_claims", "sum"))
    seg["brand_share"] = seg["brand_claims"] / seg["class_claims"]
    tiers = p24.groupby("tier").agg(prescribers=("class_claims", "size"), class_claims=("class_claims", "sum"), brand_claims=("brand_claims", "sum"), least=("class_claims", "min"))
    tiers["share_of_class_claims"], tiers["brand_share"] = tiers["class_claims"] / p24["class_claims"].sum(), tiers["brand_claims"] / tiers["class_claims"]
    rule = c.SETTINGS["target_rule"]
    floor = float(np.percentile(p24["class_claims"], rule["class_volume_at_least_percentile"]))
    targets = p24[(p24["class_claims"] >= floor) & (p24["brand_share_at_most"] <= rule["brand_share_at_most"])]
    targets[["specialty", "state", "class_claims", "brand_claims", "brand_row_present", "brand_share_at_most"]].sort_values("class_claims", ascending=False).round(3).to_csv(c.RESULTS / "target_list.csv")
    report["segments"] = {"tiers": tiers.reset_index().to_dict("records"), "tier_by_group": seg.reset_index().to_dict("records")}
    report["targets"] = {"rule": rule, "class_claims_floor": floor, "prescribers": int(len(targets)), "share_of_all_prescribers": float(len(targets) / len(p24)),
                         "class_claims_they_hold": float(targets["class_claims"].sum()), "share_of_class_claims": float(targets["class_claims"].sum() / p24["class_claims"].sum()),
                         "their_brand_share": float(targets["brand_claims"].sum() / targets["class_claims"].sum()),
                         "with_no_brand_row": int((~targets["brand_row_present"]).sum()),
                         "largest_possible_share_for_a_target_with_no_brand_row": float(10 / (floor + 10)),
                         "by_group": targets.groupby("group").size().sort_values(ascending=False).to_dict(),
                         "also_in_the_project": int(targets.index.isin(ours["npi"]).sum())}

    # 3. the brand's share
    def share_table(key, least):
        t = p24.groupby(key).agg(prescribers=("class_claims", "size"), class_claims=("class_claims", "sum"), brand_claims=("brand_claims", "sum"))
        t["brand_share"] = t["brand_claims"] / t["class_claims"]
        return t[t["class_claims"] >= least].sort_values("class_claims", ascending=False)
    by_specialty, by_state = share_table("specialty", 100_000), share_table("state", 50_000).sort_values("brand_share", ascending=False)
    report["share"] = {"overall": float(p24["brand_claims"].sum() / p24["class_claims"].sum()), "by_specialty": by_specialty.reset_index().to_dict("records"),
                       "by_state_highest": by_state.head(5).reset_index().to_dict("records"), "by_state_lowest": by_state.tail(5).reset_index().to_dict("records")}

    # 4. the change, in a fixed order
    report["change"] = {"data_first": {"rows_2023": int(len(d23)), "rows_2024": int(len(d24)), "prescribers_2023": int(len(p23)), "prescribers_2024": int(len(p24)),
                                       "brand_rows_2023": int((d23["Brnd_Name"] == c.BRAND["prescribing_brand_name"]).sum()),
                                       "brand_rows_2024": int((d24["Brnd_Name"] == c.BRAND["prescribing_brand_name"]).sum()),
                                       "duplicate_prescriber_and_drug_rows": int(d24.duplicated(["Prscrbr_NPI", "Brnd_Name", "Gnrc_Name"]).sum() + d23.duplicated(["Prscrbr_NPI", "Brnd_Name", "Gnrc_Name"]).sum())},
                        **change_in_order(p23, p24)}

    # 5. payments beside prescribing
    pay = pd.read_csv(c.DATA / "class_payments_2024.csv.gz", dtype={"Covered_Recipient_NPI": str})
    pay["npi"] = pay["Covered_Recipient_NPI"].str.replace(r"\.0$", "", regex=True)
    brand_pay = pay[pay["products"].str.contains(c.BRAND["payment_product_name"], na=False)]
    per = brand_pay.dropna(subset=["npi"]).groupby("npi").agg(dollars=("Total_Amount_of_Payment_USDollars", "sum"), payments=("Record_ID", "size"))
    p24["brand_dollars"] = per["dollars"].reindex(p24.index).fillna(0)
    p24["paid"] = pd.cut(p24["brand_dollars"], [-1, 0, 100, 1000, np.inf], labels=["No payment naming the brand", "Up to $100", "$100 to $1,000", "Over $1,000"])
    beside = p24.groupby("paid", observed=True).agg(prescribers=("class_claims", "size"), class_claims=("class_claims", "sum"), brand_claims=("brand_claims", "sum"),
                                                    median_class_claims=("class_claims", "median"), dollars=("brand_dollars", "sum"))
    beside["brand_share"] = beside["brand_claims"] / beside["class_claims"]
    # the same comparison inside one volume tier and one specialty group, so size and specialty are held roughly level
    inside = p24[(p24["tier"] == "High (top 10%)") & (p24["group"] == "Cardiology")].groupby("paid", observed=True).agg(prescribers=("class_claims", "size"), class_claims=("class_claims", "sum"), brand_claims=("brand_claims", "sum"))
    inside["brand_share"] = inside["brand_claims"] / inside["class_claims"]
    report["payments"] = {"records_naming_the_brand": int(len(brand_pay)), "dollars": float(brand_pay["Total_Amount_of_Payment_USDollars"].sum()),
                          "records_with_no_npi": int(brand_pay["npi"].isna().sum()), "recipients_with_an_npi": int(len(per)),
                          "recipients_found_among_class_prescribers": int(per.index.isin(p24.index).sum()),
                          "share_of_recipients_found": float(per.index.isin(p24.index).mean()),
                          "share_of_records_naming_other_products_too": float((brand_pay["products_named_on_the_record"] > 1).mean()),
                          "by_nature": brand_pay.groupby("Nature_of_Payment_or_Transfer_of_Value")["Total_Amount_of_Payment_USDollars"].agg(["size", "sum"]).sort_values("sum", ascending=False).head(4).reset_index().to_dict("records"),
                          "median_payment": float(brand_pay["Total_Amount_of_Payment_USDollars"].median()),
                          "beside_prescribing": beside.reset_index().to_dict("records"), "inside_high_volume_cardiology": inside.reset_index().to_dict("records")}
    c.save_json("prescribing_layer.json", report)
    p24.drop(columns=["last_name", "first_name", "city"]).to_csv(c.DATA / "prescribers_2024.csv.gz")
    p23.drop(columns=["last_name", "first_name", "city"]).to_csv(c.DATA / "prescribers_2023.csv.gz")

    j, t, ch, pm = report["join"], report["targets"], report["change"], report["payments"]
    md = [f"# The prescribing layer: {c.CLASS['name']}, brand {c.BRAND['prescribing_brand_name']}", "", "Public Medicare Part D prescribing data, 2024 and 2023, beside public Open Payments data for 2024.", "",
          "## 1. The join", "", f"{j['found_among_class_prescribers']:,} of this project's {j['project_physicians']:,} physicians ({j['share_found']:.1%}) prescribed the class in 2024 at a level the file shows. "
          f"Seen from the other side, {j['of_them_in_the_project']:,} of the class's {j['class_prescribers']:,} prescribers ({j['share_of_class_prescribers_in_the_project']:.1%}) are in the project, and they hold "
          f"{j['share_of_class_claims_held_by_matched_prescribers']:.1%} of the class's claims. {j['class_prescribers_who_are_nurse_practitioners_or_physician_assistants']:,} of the class's prescribers are nurse practitioners or physician assistants, who are not in the project's physician file.", "",
          "## 2. Segments and the target list", "", "| Volume tier | Prescribers | Fewest class claims | Share of class claims | Brand share |", "|---|---|---|---|---|"]
    for r in sorted(report["segments"]["tiers"], key=lambda r: -r["least"]):
        md.append(f"| {r['tier']} | {r['prescribers']:,} | {r['least']:,.0f} | {r['share_of_class_claims']:.1%} | {r['brand_share']:.1%} |")
    md += ["", f"Target rule: class claims at or above the {rule['class_volume_at_least_percentile']}th percentile ({t['class_claims_floor']:,.0f} claims) and a brand share of at most {rule['brand_share_at_most']:.0%}. "
           f"{t['prescribers']:,} prescribers meet it ({t['share_of_all_prescribers']:.1%} of all). They hold {t['share_of_class_claims']:.1%} of the class's claims and give the brand {t['their_brand_share']:.1%} of them. "
           f"{t['with_no_brand_row']:,} have no row for the brand at all, which means 0 to 10 claims: at this volume that is a share of at most {t['largest_possible_share_for_a_target_with_no_brand_row']:.1%}, so they still meet the rule.", "",
           "## 3. The brand's share of the class", "", f"Overall: {report['share']['overall']:.1%}.", "", "| Specialty | Prescribers | Class claims | Brand share |", "|---|---|---|---|"]
    for r in report["share"]["by_specialty"]:
        md.append(f"| {r['specialty']} | {r['prescribers']:,} | {r['class_claims']:,.0f} | {r['brand_share']:.1%} |")
    md += ["", "Highest by state: " + ", ".join(f"{r['state']} {r['brand_share']:.1%}" for r in report["share"]["by_state_highest"]) + ". Lowest: " + ", ".join(f"{r['state']} {r['brand_share']:.1%}" for r in report["share"]["by_state_lowest"]) + ".", "",
           "## 4. The change in the brand's claims, 2023 to 2024", "", f"Brand claims went from {ch['brand_claims_before']:,.0f} to {ch['brand_claims_after']:,.0f}: {ch['change']:+,.0f}. The class went from {ch['class_claims_before']:,.0f} to {ch['class_claims_after']:,.0f}.", "",
           "| In this order | Claims |", "|---|---|", f"| The data: rows, prescribers and duplicates checked first | {ch['data_first']['duplicate_prescriber_and_drug_rows']} duplicate rows |",
           f"| Prescribers who left the file ({ch['prescribers']['left']:,}) | {ch['parts']['prescribers_who_left_the_file']:+,.0f} |", f"| Prescribers new to the file ({ch['prescribers']['new']:,}) | {ch['parts']['prescribers_new_to_the_file']:+,.0f} |",
           f"| Mix: the same prescribers ({ch['prescribers']['in_both_years']:,}) wrote more of the class, at last year's share | {ch['parts']['mix_more_or_less_class_volume_at_last_years_share']:+,.0f} |",
           f"| Rate: the brand's share fell or rose for each of them | {ch['parts']['rate_the_brands_share_for_each_prescriber']:+,.0f} |", f"| Total | {ch['change']:+,.0f} |", "",
           "## 5. Payments beside prescribing", "", f"{pm['records_naming_the_brand']:,} payment records in 2024 name the brand, ${pm['dollars']:,.0f} in all, with a median of ${pm['median_payment']:.2f}. "
           f"The two largest kinds: " + "; ".join(f"{n['Nature_of_Payment_or_Transfer_of_Value'].split(',')[0].lower()}, {n['size']:,} records and ${n['sum']:,.0f}" for n in pm["by_nature"][:2]) + f". {pm['recipients_with_an_npi']:,} recipients have an NPI, and {pm['recipients_found_among_class_prescribers']:,} of them ({pm['share_of_recipients_found']:.1%}) are among the class's prescribers.", "",
           "| Payments naming the brand, 2024 | Prescribers | Median class claims | Brand share |", "|---|---|---|---|"]
    for r in pm["beside_prescribing"]:
        md.append(f"| {r['paid']} | {r['prescribers']:,} | {r['median_class_claims']:,.0f} | {r['brand_share']:.1%} |")
    md += ["", "Inside one group, high-volume cardiology: " + "; ".join(f"{r['paid']}: {r['prescribers']:,} prescribers, brand share {r['brand_share']:.1%}" for r in pm["inside_high_volume_cardiology"]) + ".", "",
           "These rows sit side by side. They do not show that a payment changes prescribing. A company pays the prescribers it already works with, larger prescribers are visited more, and both files cover one year."]
    (c.RESULTS / "prescribing_layer.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md[4:]))
