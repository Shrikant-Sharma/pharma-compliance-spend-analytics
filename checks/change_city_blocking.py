"""
My change (step 11): the city added to the name blocking, measured against the NPI.

Step 13 compares each payment recipient with the prescribers who share their state and the first
letter of their last name. This change also asks for the same city. Everything else is step 13's:
the same 8,000 recipients, the same similarity, the same tie rule and the same scoring. So the only
difference between the two tables is the block.

Usage:  python checks/change_city_blocking.py          after step 13
Output: results/change_city_blocking.md and results/change_city_blocking.json
"""
import importlib.util
from collections import defaultdict

import pandas as pd

from common_checks import c, table
import names

spec = importlib.util.spec_from_file_location("name_matching", c.ROOT / "pipeline" / "13_name_matching.py")
step13 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(step13)


def city(text):
    return str(text).upper().strip()


def measure(with_city, pres, people):
    """Step 13's matching with one change: the block's key. Returns the exact rule and every cut-off."""
    block_key = (lambda state, last, town: (state, last[:1], town)) if with_city else (lambda state, last, town: (state, last[:1]))
    blocks, exact_index = defaultdict(list), defaultdict(set)
    for last, first, town, state, npi in zip(pres["Prscrbr_Last_Org_Name"], pres["Prscrbr_First_Name"], pres["Prscrbr_City"], pres["Prscrbr_State_Abrvtn"], pres["Prscrbr_NPI"]):
        last = names.clean(last)
        if last:
            k = (last, names.clean(first), city(town), npi)
            blocks[block_key(state, last, city(town))].append(k)
            exact_index[(state, k[0], k[1]) + ((k[2],) if with_city else ())].add(npi)
    known = set(pres["Prscrbr_NPI"])
    matches, truth, in_file, exact = {}, {}, {}, {}
    for i, (last, first, town, state, npi) in enumerate(zip(people["Covered_Recipient_Last_Name"], people["Covered_Recipient_First_Name"], people["Recipient_City"], people["Recipient_State"], people["npi"])):
        person = (names.clean(last), names.clean(first), city(town), npi)
        truth[i], in_file[i] = npi, npi in known
        matches[i] = step13.best_match(person, blocks.get(block_key(state, person[0], person[2]), []))
        same = exact_index.get((state, person[0], person[1]) + ((person[2],) if with_city else ()), set())
        exact[i] = next(iter(same)) if len(same) == 1 else None
    findable = sum(in_file.values())
    made = [(i, npi) for i, npi in exact.items() if npi is not None]
    right = sum(truth[i] == npi for i, npi in made)
    rows = [{"rule": "Exact cleaned name" + (", state and city" if with_city else " and state"), "matches_made": len(made), "right": right,
             "wrong": len(made) - right, "precision": right / len(made), "recall": right / findable}]
    for cut in sorted(set(step13.CUTS + [c.SETTINGS["name_match_cut_off"]]), reverse=True):
        s = step13.score(matches, truth, in_file, cut)
        rows.append({"rule": f"Similarity at least {cut:.2f}", **{k: s[k] for k in ("matches_made", "right", "wrong", "precision", "recall")}})
    return rows, findable, sum(len(b) for b in blocks.values()) / max(1, len(blocks))


if __name__ == "__main__":
    pres = pd.read_csv(c.DATA / "part_d_2024.csv.gz", dtype={"Prscrbr_NPI": str}).drop_duplicates("Prscrbr_NPI")
    pay = pd.read_csv(c.DATA / "class_payments_2024.csv.gz", dtype={"Covered_Recipient_NPI": str}).dropna(subset=["Covered_Recipient_NPI"])
    pay["npi"] = pay["Covered_Recipient_NPI"].str.replace(r"\.0$", "", regex=True)
    people = pay.drop_duplicates("npi").sample(step13.SAMPLE, random_state=42)          # step 13's sample, drawn the same way
    before, findable, size_before = measure(False, pres, people)
    after, _, size_after = measure(True, pres, people)
    town_agrees = (people.merge(pres, left_on="npi", right_on="Prscrbr_NPI")
                   .pipe(lambda d: (d["Recipient_City"].map(city) == d["Prscrbr_City"].map(city)).mean()))
    rows = [[b["rule"].replace(" and state", ""), f"{b['precision']:.1%}", f"{b['recall']:.1%}", f"{b['wrong']:,}",
             f"{a['precision']:.1%}", f"{a['recall']:.1%}", f"{a['wrong']:,}"] for b, a in zip(before, after)]
    md = ["# My change: the city added to the name blocking", "",
          f"{len(people):,} payment recipients, the same sample as step 13, {findable:,} of them truly in the prescriber file. "
          f"A block held {size_before:,.1f} prescribers on average by state and first letter, and {size_after:,.1f} with the city added. "
          f"For recipients truly in the file, the city in the payment file matches the city in the prescriber file for {town_agrees:.1%}.", ""]
    md += table(["Rule", "State and letter: precision", "Recall", "Wrong", "With the city: precision", "Recall", "Wrong"], rows)
    (c.RESULTS / "change_city_blocking.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    c.save_json("change_city_blocking.json", {"recipients": len(people), "really_in_the_prescriber_file": findable, "city_agrees_for_true_matches": float(town_agrees),
                                              "mean_block_size": {"state_and_letter": size_before, "state_letter_and_city": size_after},
                                              "state_and_letter": before, "state_letter_and_city": after})
    print("\n".join(md))
