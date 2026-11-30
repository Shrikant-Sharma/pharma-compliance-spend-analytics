"""
Step 13. Match people by name, and measure the matching against the key.

Both public files carry the NPI, so this project joins on it. Many real sources do not share a
key, and then people are matched by name. This step pretends the NPI is not there, matches payment
recipients to prescribers by name and state, and then uses the NPI to score the result:

  precision   of the matches made, the share that are the same person
  recall      of the recipients who really are in the prescriber file, the share found

Candidates share a state and the first letter of the last name. A candidate's similarity is
Jaro-Winkler on the cleaned last name (60%) and first name (40%). The best candidate at or above
the cut-off is the match. When two candidates tie for best, the city breaks the tie, and if it
cannot, no match is made.

The cut-off is a decision. It is read from settings.json, and the table shows what each would do.

Usage:  python pipeline/13_name_matching.py          about 2 minutes
Output: results/name_matching.json, results/name_matching.md
"""
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import common as c
import names

CUTS = [1.00, 0.98, 0.96, 0.94, 0.92, 0.90, 0.88, 0.85]
SAMPLE = 8000


def best_match(person, block):
    """person and candidates are (last, first, city, npi). Returns (similarity, npi or None when tied)."""
    scored = sorted(((names.similarity(person[0], person[1], k[0], k[1]), k) for k in block), key=lambda t: -t[0])
    if not scored:
        return 0.0, None
    top = [k for s, k in scored if s == scored[0][0]]
    if len({k[3] for k in top}) > 1:
        same_city = [k for k in top if k[2] == person[2]]
        return scored[0][0], same_city[0][3] if len({k[3] for k in same_city}) == 1 else None
    return scored[0][0], top[0][3]


def score(matches, truth, in_file, cut):
    made = [(person, npi) for person, (s, npi) in matches.items() if s >= cut and npi is not None]
    right = sum(truth[person] == npi for person, npi in made)
    findable = sum(in_file.values())
    return {"cut_off": cut, "matches_made": len(made), "right": right, "wrong": len(made) - right,
            "precision": right / len(made) if made else None, "recall": right / findable,
            "tied_and_left_unmatched": sum(1 for s, npi in matches.values() if s >= cut and npi is None)}


if __name__ == "__main__":
    pres = pd.read_csv(c.DATA / "part_d_2024.csv.gz", dtype={"Prscrbr_NPI": str}).drop_duplicates("Prscrbr_NPI")
    pay = pd.read_csv(c.DATA / "class_payments_2024.csv.gz", dtype={"Covered_Recipient_NPI": str}).dropna(subset=["Covered_Recipient_NPI"])
    pay["npi"] = pay["Covered_Recipient_NPI"].str.replace(r"\.0$", "", regex=True)
    people = pay.drop_duplicates("npi").sample(SAMPLE, random_state=42)

    blocks = defaultdict(list)
    for last, first, city, state, npi in zip(pres["Prscrbr_Last_Org_Name"], pres["Prscrbr_First_Name"], pres["Prscrbr_City"], pres["Prscrbr_State_Abrvtn"], pres["Prscrbr_NPI"]):
        last = names.clean(last)
        if last:
            blocks[(state, last[0])].append((last, names.clean(first), str(city).upper().strip(), npi))
    known = set(pres["Prscrbr_NPI"])
    matches, truth, in_file, exact = {}, {}, {}, {}
    exact_index = defaultdict(set)
    for (state, _), block in blocks.items():
        for k in block:
            exact_index[(state, k[0], k[1])].add(k[3])
    for i, (last, first, city, state, npi) in enumerate(zip(people["Covered_Recipient_Last_Name"], people["Covered_Recipient_First_Name"], people["Recipient_City"], people["Recipient_State"], people["npi"])):
        person = (names.clean(last), names.clean(first), str(city).upper().strip(), npi)
        truth[i], in_file[i] = npi, npi in known
        matches[i] = best_match(person, blocks.get((state, person[0][:1]), []))
        same = exact_index.get((state, person[0], person[1]), set())
        exact[i] = next(iter(same)) if len(same) == 1 else None
    findable = sum(in_file.values())
    exact_made = [(i, npi) for i, npi in exact.items() if npi is not None]
    exact_right = sum(truth[i] == npi for i, npi in exact_made)
    chosen = c.SETTINGS["name_match_cut_off"]
    report = {"recipients_sampled": len(people), "really_in_the_prescriber_file": findable, "prescribers": int(len(pres)),
              "exact_name_and_state": {"matches_made": len(exact_made), "right": exact_right, "wrong": len(exact_made) - exact_right,
                                       "precision": exact_right / len(exact_made), "recall": exact_right / findable,
                                       "names_shared_by_two_or_more_prescribers_in_a_state": sum(1 for v in exact_index.values() if len(v) > 1)},
              "by_cut_off": [score(matches, truth, in_file, cut) for cut in sorted(set(CUTS + [chosen]), reverse=True)], "chosen_cut_off": chosen}
    # what the fuzzy part adds over exact matching, and what it gets wrong
    at = next(r for r in report["by_cut_off"] if r["cut_off"] == chosen)
    report["at_the_chosen_cut_off"] = at
    examples = {"found_only_by_fuzzy": [], "wrong": []}
    rows = list(zip(people["Covered_Recipient_Last_Name"], people["Covered_Recipient_First_Name"]))
    by_npi = pres.set_index("Prscrbr_NPI")
    for i, (s, npi) in matches.items():
        if s >= chosen and npi is not None and s < 1.0:
            kind = "found_only_by_fuzzy" if truth[i] == npi else "wrong"
            if len(examples[kind]) < 6:
                examples[kind].append(f"{names.clean(rows[i][0])}, {names.clean(rows[i][1])} / {names.clean(by_npi.loc[npi, 'Prscrbr_Last_Org_Name'])}, {names.clean(by_npi.loc[npi, 'Prscrbr_First_Name'])} ({s:.2f})")
    report["example_pairs"] = examples
    c.save_json("name_matching.json", report)

    e = report["exact_name_and_state"]
    md = ["# Matching people by name, measured against the NPI", "", f"{len(people):,} payment recipients were matched by name and state to {len(pres):,} prescribers. {findable:,} of them really are in the prescriber file, by NPI.", "",
          "| Rule | Matches made | Right | Wrong | Precision | Recall | Tied, left unmatched |", "|---|---|---|---|---|---|---|",
          f"| Exact cleaned name and state, one candidate only | {e['matches_made']:,} | {e['right']:,} | {e['wrong']:,} | {e['precision']:.1%} | {e['recall']:.1%} | |"]
    for r in report["by_cut_off"]:
        mark = " (chosen)" if r["cut_off"] == chosen else ""
        md.append(f"| Similarity at least {r['cut_off']:.2f}{mark} | {r['matches_made']:,} | {r['right']:,} | {r['wrong']:,} | {r['precision']:.1%} | {r['recall']:.1%} | {r['tied_and_left_unmatched']:,} |")
    md += ["", "Pairs the fuzzy rule found and exact matching missed (payment file / prescriber file, similarity): " + "; ".join(examples["found_only_by_fuzzy"]) + ".", "",
           "Pairs it got wrong: " + "; ".join(examples["wrong"]) + "."]
    (c.RESULTS / "name_matching.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md[2:]))
