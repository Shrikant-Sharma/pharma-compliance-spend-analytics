"""
Shared by the prescribing steps: settings, file places, the public sources.

Sources, all public:
  CMS Open Payments, general payments, program year 2024 (the year this project already uses)
  CMS Medicare Part D Prescribers, by Provider and Drug, data years 2024 and 2023
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "prescribing"          # downloaded extracts: not committed
RESULTS = ROOT / "results"
SETTINGS = json.loads((ROOT / "settings.json").read_text(encoding="utf-8"))
CLASS, BRAND = SETTINGS["drug_class"], SETTINGS["brand"]

PART_D = {2024: "https://data.cms.gov/data-api/v1/dataset/9552739e-3d05-4c1b-8eff-ecabf391e2e5/data",
          2023: "https://data.cms.gov/data-api/v1/dataset/e54db557-cd82-4e91-a0fe-61aad5865d69/data"}
PART_D_PAGE = "https://data.cms.gov/provider-summary-by-type-of-service/medicare-part-d-prescribers/medicare-part-d-prescribers-by-provider-and-drug"
PAYMENTS_2024 = "https://download.cms.gov/openpayments/PGYR2024_P06302026_06032026/OP_DTL_GNRL_PGYR2024_P06302026_06032026.csv"
PAYMENTS_PAGE = "https://openpaymentsdata.cms.gov/dataset/e6b17c6a-2534-4207-a4a1-6746a14911ff"
PHYSICIANS = ROOT / "output" / "hcp_features_with_flags.csv"      # this project's physicians, from the notebooks


def save_json(name, data):
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / name).write_text(json.dumps(data, indent=1, default=float), encoding="utf-8")


def read_json(name):
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))
