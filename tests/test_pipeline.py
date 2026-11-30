"""
Checks that need no download and no account. They run on every push.

    python -m pytest -q
"""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import common as c  # noqa: E402
import monitors  # noqa: E402
import names  # noqa: E402

SAMPLE = ROOT / "tests" / "sample"
NOW, BEFORE = (pd.read_csv(SAMPLE / f"part_d_{y}.csv.gz", dtype={"Prscrbr_NPI": str}) for y in (2024, 2023))
PAY = pd.read_csv(SAMPLE / "class_payments_2024.csv.gz", dtype={"Covered_Recipient_NPI": str})
CONFIG = monitors.load_config(ROOT)


def step(name):
    spec = importlib.util.spec_from_file_location(name[3:-3], ROOT / "pipeline" / name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


LAYER, MATCH = step("12_prescribing_layer.py"), step("13_name_matching.py")


def values(now=NOW, before=BEFORE, pay=PAY, rows=15_498_687):
    physicians = pd.Series(sorted(set(NOW["Prscrbr_NPI"]))[:150] + ["1"] * 350)          # 30% of "the project's physicians" prescribe the class
    return monitors.measure(now, before, pay, physicians, c.SETTINGS, {"rows_in_the_full_file": rows})


def failed(v):
    return {m["name"] for m in monitors.judge(v, CONFIG) if not m["passed"]}


# ---- settings
def test_settings_name_one_brand_inside_the_class():
    assert c.BRAND["generic_name"] in c.CLASS["generic_names"] and c.BRAND["payment_product_name"] in c.CLASS["payment_product_names"]
    assert 0 < c.SETTINGS["target_rule"]["brand_share_at_most"] < 1 and 0.5 < c.SETTINGS["name_match_cut_off"] <= 1


# ---- the prescribing layer
def test_one_row_for_each_prescriber_and_shares_between_0_and_1():
    p = LAYER.prescribers(NOW)
    assert p.index.is_unique and len(p) == NOW["Prscrbr_NPI"].nunique()
    assert p["class_claims"].sum() == NOW["Tot_Clms"].sum() and p["brand_share"].between(0, 1).all()
    assert (p["class_claims"] >= 11).all()                       # the file never holds a row of 10 or fewer claims


def test_a_missing_brand_row_means_0_to_10_claims_not_zero():
    p = LAYER.prescribers(NOW)
    hidden = p[~p["brand_row_present"]]
    assert len(hidden) > 0 and (hidden["brand_share"] == 0).all()
    assert np.allclose(hidden["brand_share_at_most"], 10 / (hidden["class_claims"] + 10)) and (hidden["brand_share_at_most"] > 0).all()


def test_the_change_splits_into_parts_that_add_up():
    def frame(rows):
        return pd.DataFrame(rows, columns=["npi", "class_claims", "brand_claims"]).set_index("npi").assign(brand_share=lambda d: d["brand_claims"] / d["class_claims"])
    before = frame([("a", 100, 50), ("b", 200, 20), ("left", 40, 40)])
    after = frame([("a", 200, 100), ("b", 200, 10), ("new", 30, 15)])
    out = LAYER.change_in_order(before, after)
    assert out["parts"] == {"prescribers_who_left_the_file": -40.0, "prescribers_new_to_the_file": 15.0,
                            "mix_more_or_less_class_volume_at_last_years_share": 50.0, "rate_the_brands_share_for_each_prescriber": -10.0}
    assert out["change"] == 15.0 == sum(out["parts"].values())
    real = LAYER.change_in_order(LAYER.prescribers(BEFORE), LAYER.prescribers(NOW))
    assert sum(real["parts"].values()) == pytest.approx(real["change"])


def test_volume_tiers_keep_equal_prescribers_together():
    claims = pd.Series([11] * 50 + [50] * 40 + [500] * 10)
    tiers = LAYER.volume_tier(claims)
    assert tiers.groupby(claims).nunique().max() == 1 and tiers.value_counts().to_dict() == {"Low (bottom 50%)": 50, "Middle (next 40%)": 40, "High (top 10%)": 10}


def test_the_shipped_results_agree_with_each_other():
    r = c.read_json("prescribing_layer.json")
    ch = r["change"]
    assert sum(ch["parts"].values()) == pytest.approx(ch["change"]) and ch["data_first"]["duplicate_prescriber_and_drug_rows"] == 0
    assert sum(t["prescribers"] for t in r["segments"]["tiers"]) == r["join"]["class_prescribers"]
    targets = pd.read_csv(ROOT / "results" / "target_list.csv")
    assert len(targets) == r["targets"]["prescribers"] and (targets["brand_share_at_most"] <= r["targets"]["rule"]["brand_share_at_most"]).all()
    assert not [col for col in targets.columns if "name" in col.lower()]          # the list carries no names


# ---- names
def test_names_are_cleaned_the_same_way_on_both_sides():
    assert names.clean("O'Brien-Smith Jr.") == "OBRIEN SMITH" and names.clean(" van  Riessen, MD ") == "VAN RIESSEN" and names.clean(None) == "NONE"


def test_jaro_winkler_on_known_pairs():
    assert names.jaro_winkler("MARTHA", "MARTHA") == 1.0 and names.jaro_winkler("", "A") == 0.0
    assert names.jaro_winkler("MARTHA", "MARHTA") == pytest.approx(0.9611, abs=1e-4)      # the textbook pair
    assert names.jaro_winkler("DWAYNE", "DUANE") == pytest.approx(0.84, abs=1e-4)
    assert names.similarity("WILKES", "ANDREW", "WILKS", "ANDREW") > 0.95 > names.similarity("WILKES", "ANDREW", "WALKER", "ANN")


def test_a_tie_is_broken_by_city_or_left_unmatched():
    block = [("SMITH", "JOHN", "BOSTON", "1"), ("SMITH", "JOHN", "SALEM", "2")]
    assert MATCH.best_match(("SMITH", "JOHN", "SALEM", None), block) == (1.0, "2")
    assert MATCH.best_match(("SMITH", "JOHN", "LOWELL", None), block) == (1.0, None)
    assert MATCH.best_match(("SMITH", "JOHN", "LOWELL", None), []) == (0.0, None)


def test_matching_is_scored_against_the_key():
    matches = {0: (1.0, "a"), 1: (0.93, "x"), 2: (0.80, "c"), 3: (0.95, None)}
    truth, in_file = {0: "a", 1: "b", 2: "c", 3: "d"}, {0: True, 1: True, 2: True, 3: False}
    out = MATCH.score(matches, truth, in_file, 0.92)
    assert (out["matches_made"], out["right"], out["wrong"], out["tied_and_left_unmatched"]) == (2, 1, 1, 1)
    assert out["precision"] == 0.5 and out["recall"] == pytest.approx(1 / 3)
    shipped = c.read_json("name_matching.json")["by_cut_off"]
    assert [r["wrong"] for r in shipped] == sorted(r["wrong"] for r in shipped)          # a lower cut-off never makes fewer wrong matches


# ---- the monitors: each one must fail when its defect is planted
def test_the_sample_passes_the_checks_that_cannot_depend_on_its_size():
    assert not failed(values()) & {"duplicate_prescriber_drug_rows", "npi_not_ten_digits", "rows_under_the_publication_floor", "payments_rows_read", "last_name_agreement"}


@pytest.mark.parametrize("monitor,plant", [
    ("payments_rows_read", lambda: values(rows=9_000_000)),
    ("class_payment_rows_without_npi", lambda: values(pay=PAY.assign(Covered_Recipient_NPI=PAY["Covered_Recipient_NPI"].where(PAY.index % 10 != 0)))),
    ("prescribing_rows_change", lambda: values(now=NOW.iloc[: len(NOW) // 2])),
    ("duplicate_prescriber_drug_rows", lambda: values(now=pd.concat([NOW, NOW.head(3)]))),
    ("npi_not_ten_digits", lambda: values(now=NOW.assign(Prscrbr_NPI=NOW["Prscrbr_NPI"].where(NOW.index != 0, "12345")))),
    ("rows_under_the_publication_floor", lambda: values(now=NOW.assign(Tot_Clms=NOW["Tot_Clms"].where(NOW.index != 0, 7)))),
    ("patient_count_hidden_share", lambda: values(now=NOW.assign(Tot_Benes=np.nan))),
    ("brand_names_not_in_settings", lambda: values(now=NOW.assign(Brnd_Name=NOW["Brnd_Name"].where(NOW.index > 5, [f"New brand {i}" for i in range(len(NOW))])))),
    ("class_claims_change", lambda: values(now=NOW.assign(Tot_Clms=NOW["Tot_Clms"] * 2))),
    ("brand_claims_change", lambda: values(now=NOW.assign(Tot_Clms=NOW["Tot_Clms"].where(NOW["Brnd_Name"] != "Xarelto", NOW["Tot_Clms"] * 3)))),
    ("paid_recipients_found_among_prescribers", lambda: values(now=NOW.assign(Prscrbr_NPI=NOW["Prscrbr_NPI"].str[::-1]))),
    ("project_physicians_found_among_prescribers", lambda: values(now=NOW.assign(Prscrbr_NPI=NOW["Prscrbr_NPI"].str[::-1]))),
    ("last_name_agreement", lambda: values(now=NOW.assign(Prscrbr_Last_Org_Name="Someone"))),
    ("state_agreement", lambda: values(now=NOW.assign(Prscrbr_State_Abrvtn="ZZ"))),
    ("specialty_agreement", lambda: values(now=NOW.assign(Prscrbr_Type=NOW["Prscrbr_Type"].map(lambda s: "Family Practice" if s == "Cardiology" else "Cardiology")))),
])
def test_each_monitor_fails_on_its_planted_defect(monitor, plant):
    assert monitor in failed(plant())


def test_every_monitor_has_a_limit_an_owner_and_a_consequence_and_a_missing_value_fails():
    measured = set(values())
    for m in CONFIG["monitors"]:
        assert m["name"] in measured and ("min" in m or "max" in m) and m["owner"] and m["on_failure"] in ("stop", "warn")
    assert all(not m["passed"] for m in monitors.judge({}, CONFIG))


def test_a_cardiologists_taxonomy_string_is_read_as_cardiology():
    assert monitors.payment_group("Allopathic & Osteopathic Physicians|Internal Medicine|Cardiovascular Disease") == "Cardiology"
    assert monitors.payment_group("Allopathic & Osteopathic Physicians|Internal Medicine") == "Internal medicine" and monitors.payment_group("Dental Providers|Dentist") is None


# ---- the Spark job, on the sample, with parquet tables in place of Delta
def test_the_job_runs_on_the_sample_and_agrees_with_pandas(tmp_path):
    pytest.importorskip("pyspark")
    done = subprocess.run([sys.executable, str(ROOT / "databricks" / "prescribing_job.py"), "--task", "all", "--source", str(SAMPLE),
                           "--target", str(tmp_path), "--format", "parquet"], capture_output=True, text=True)
    if done.returncode != 0 and "JAVA" in (done.stderr + done.stdout).upper() and "prescribing_rows_change" not in done.stdout:
        pytest.skip("Spark needs Java on this machine")
    assert done.returncode == 0, done.stderr[-800:]
    assert {"bronze_part_d_2024", "silver_prescribers", "silver_recipient_features", "gold_target_list", "gold_brand_change"} <= {p.name for p in tmp_path.iterdir()}
    p_now, p_before = LAYER.prescribers(NOW), LAYER.prescribers(BEFORE)
    change = pd.read_parquet(tmp_path / "gold_brand_change").iloc[0]
    ours = LAYER.change_in_order(p_before, p_now)
    assert change["change"] == pytest.approx(ours["change"]) and change["mix"] == pytest.approx(ours["parts"]["mix_more_or_less_class_volume_at_last_years_share"])
    tiers = pd.read_parquet(tmp_path / "gold_volume_tiers").set_index("tier")["prescribers"].to_dict()
    assert tiers == LAYER.volume_tier(p_now["class_claims"]).value_counts().to_dict()
    silver = pd.read_parquet(tmp_path / "silver_prescribers")
    assert len(silver) == len(p_now) + len(p_before)


def test_the_job_definition_runs_the_monitors_before_anything_is_built_on_the_data():
    job = json.loads((ROOT / "databricks" / "job.json").read_text(encoding="utf-8"))
    order = {t["task_key"]: [d["task_key"] for d in t.get("depends_on", [])] for t in job["tasks"]}
    assert order == {"bronze": [], "monitors": ["bronze"], "silver": ["monitors"], "gold": ["silver"]}
    assert all(t["spark_python_task"]["parameters"][1] == t["task_key"] for t in job["tasks"])


# ---- the repository
def test_requirements_can_be_read_and_downloads_stay_out_of_the_repository():
    assert (ROOT / "requirements.txt").read_bytes()[:2] not in (b"\xff\xfe", b"\xfe\xff")           # it was once saved as UTF-16
    assert "data/" in (ROOT / ".gitignore").read_text(encoding="utf-8")
