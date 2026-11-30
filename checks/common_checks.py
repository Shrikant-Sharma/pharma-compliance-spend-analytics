"""Shared by the run's checks: where things are, and one file that records whether each check passed."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import common as c  # noqa: E402

REFERENCE = c.DATA / "reference_build_2026-11-23"        # the zip's results, and in config/ its settings.json and monitors.json
STATUS = c.RESULTS / "run_checks.json"


def record(name, passed, what):
    """Add one check's result to results/run_checks.json."""
    status = json.loads(STATUS.read_text(encoding="utf-8")) if STATUS.exists() else {}
    status[name] = {"passed": bool(passed), "what": what}
    STATUS.write_text(json.dumps(status, indent=1), encoding="utf-8")


def table(header, rows):
    """A markdown table from a header and rows of strings."""
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    return out + ["| " + " | ".join(str(x) for x in row) + " |" for row in rows]
