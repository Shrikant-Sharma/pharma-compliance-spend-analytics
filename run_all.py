"""
Every step of the run that needs no key, no account and no decision, in order.

    python run_all.py              every step, from the start
    python run_all.py --from 6     from step 6 on: after a decision changes settings.json or monitors.json
    python run_all.py --list       the steps and their numbers

Each step runs with this folder's .venv Python. Its name, everything it prints and how long it took
go to the screen and to results/run_log.txt. The run stops at the first failure and says how to start
again from that step. Each step has a short label (3 to 9, D and S): python run_all.py --list shows them.
"""
import datetime
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOG = ROOT / "results" / "run_log.txt"
JOB = ["databricks/prescribing_job.py", "--task", "all", "--source", "data/prescribing", "--target", "data/prescribing/tables", "--format", "parquet"]
STEPS = [
    ("3", "The payments stream: the full 2024 Open Payments file, kept only where it names the class", ["pipeline/10_fetch_class_payments.py"]),
    ("4", "The prescribing data: the class's Part D rows for 2024 and 2023", ["pipeline/11_fetch_prescribing.py"]),
    ("6", "The prescribing layer: join, segments, target list, share, the change in order, payments beside", ["pipeline/12_prescribing_layer.py"]),
    ("7", "Name matching, scored against the NPI", ["pipeline/13_name_matching.py"]),
    ("8a", "The fifteen monitors", ["pipeline/14_monitors.py"]),
    ("8b", "A planted defect: the 2024 extract cut to half in a copy", ["checks/plant_a_defect.py"]),
    ("9a", "The job on local Spark: bronze, monitors, silver, gold, as parquet tables", JOB),
    ("9b", "The job's tables against the layer's numbers (pipeline step 12)", ["checks/job_against_pandas.py"]),
    ("9c", "The job on the halved copy: it must stop at its monitors task", ["checks/job_stops_on_the_defect.py"]),
    ("D", "The options for decisions 1 and 2, on this run's data", ["checks/decision_options.py"]),
    ("S", "The summary: my numbers beside the build's", ["checks/run_summary.py"]),
]


def venv_python():
    for candidate in (ROOT / ".venv" / "Scripts" / "python.exe", ROOT / ".venv" / "bin" / "python"):
        if candidate.exists():
            return str(candidate)
    return sys.executable


def say(log, text):
    print(text, flush=True)
    log.write(text + "\n")
    log.flush()


def environment(python):
    env = dict(os.environ, PYTHONUTF8="1", PYTHONUNBUFFERED="1", PYSPARK_PYTHON=python, PYSPARK_DRIVER_PYTHON=python)
    env.setdefault("PYSPARK_SUBMIT_ARGS", "--master local[2] --driver-memory 4g pyspark-shell")   # 2 cores, as the build ran
    hadoop = Path("C:/hadoop")
    if platform.system() == "Windows" and "HADOOP_HOME" not in env and (hadoop / "bin" / "winutils.exe").exists():
        env["HADOOP_HOME"] = str(hadoop)
        env["PATH"] = str(hadoop / "bin") + os.pathsep + env["PATH"]
    return env


def versions(python, env):
    code = ("import sys, platform, numpy, pandas, pyarrow, pyspark, pytest; "
            "print(f'Python {sys.version.split()[0]} on {platform.platform()}, {__import__(\"os\").cpu_count()} threads; "
            "numpy {numpy.__version__}, pandas {pandas.__version__}, pyarrow {pyarrow.__version__}, pyspark {pyspark.__version__}, pytest {pytest.__version__}')")
    lines = []
    for command in ([python, "-c", code], ["java", "-version"]):
        try:
            done = subprocess.run(command, capture_output=True, text=True, env=env, timeout=120)
            out = (done.stdout + done.stderr).strip().splitlines()
            lines.append(next((l for l in out if "version" in l.lower() or l.startswith("Python")), out[0] if out else "(nothing printed)"))
        except Exception as e:                                     # noqa: BLE001
            lines.append(f"{command[0]}: {e}")
    lines.append(f"HADOOP_HOME={env.get('HADOOP_HOME', '(not set)')}; PYSPARK_SUBMIT_ARGS={env.get('PYSPARK_SUBMIT_ARGS')}")
    return "\n".join(lines)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    args = sys.argv[1:]
    if "--list" in args:
        for key, name, _ in STEPS:
            print(f"{key:>3}  {name}")
        raise SystemExit(0)
    first = args[args.index("--from") + 1] if "--from" in args else None
    keys = [key for key, _, _ in STEPS]
    if first and first not in keys:
        raise SystemExit("No step " + first + ". Use one of: " + ", ".join(keys))
    start_at = keys.index(first) if first else 0
    python = venv_python()
    env = environment(python)
    LOG.parent.mkdir(exist_ok=True)
    began = time.time()
    with open(LOG, "a" if first else "w", encoding="utf-8") as log:
        say(log, f"Run started {datetime.datetime.now():%Y-%m-%d %H:%M}" + (f", from step {first}" if first else ""))
        say(log, versions(python, env))
        if platform.system() == "Windows" and sys.version_info >= (3, 12) and python == sys.executable:
            say(log, "Note: PySpark 3.5 on Windows needs Python 3.11. This Python is newer, so the Spark steps may crash.")
        took = []
        for key, name, command in STEPS[start_at:]:
            say(log, f"\n===== {key}. {name}\n> python {' '.join(command)}")
            t0 = time.time()
            process = subprocess.Popen([python, *command], cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                       text=True, encoding="utf-8", errors="replace")
            for line in process.stdout:
                say(log, line.rstrip("\n"))
            code = process.wait()
            seconds = time.time() - t0
            took.append((f"{key}. {name}", seconds))
            if code != 0:
                say(log, f"\nFAILED at step {key} after {seconds:,.0f} seconds (exit code {code}). The error is above. "
                         f"After the fix: python run_all.py --from {key}")
                raise SystemExit(code)
            say(log, f"----- done in {seconds:,.0f} seconds")
        say(log, "\n===== All steps finished")
        for name, seconds in took:
            say(log, f"{seconds:7,.0f} s   {name[:80]}")
        say(log, f"{time.time() - began:7,.0f} s   in all")
