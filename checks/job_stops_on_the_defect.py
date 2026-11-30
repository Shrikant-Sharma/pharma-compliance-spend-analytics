"""
Step 9c. The job, run on the halved copy from step 8b, must stop at its monitors task.

Runs the whole job on data/prescribing/defect into a separate folder of tables. The monitors task
must fail on the change in prescribing rows, the job must end with an error, and no silver or gold
table may be written.

Usage:  python checks/job_stops_on_the_defect.py
Output: results/job_defect_check.md
"""
import shutil
import subprocess
import sys

from common_checks import c, record

if __name__ == "__main__":
    source, target = c.DATA / "defect", c.DATA / "tables_defect"
    if not (source / "part_d_2024.csv.gz").exists():
        raise SystemExit("No halved copy. Run step 8b first: python run_all.py --from 8b")
    shutil.rmtree(target, ignore_errors=True)
    done = subprocess.run([sys.executable, str(c.ROOT / "databricks" / "prescribing_job.py"), "--task", "all", "--source", str(source),
                           "--target", str(target), "--format", "parquet"], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=c.ROOT)
    said = done.stdout + done.stderr
    lines = [l for l in said.splitlines() if l.startswith(("task:", "pass ", "FAIL ")) or "Stopped by" in l]
    written = sorted(p.name for p in target.iterdir()) if target.exists() else []
    built = [n for n in written if n.startswith(("silver_", "gold_"))]
    ok = done.returncode != 0 and "Stopped by: prescribing_rows_change" in said and not built
    md = ["# The job on the halved copy", "", "The whole job, run on data/prescribing/defect: the 2024 extract cut to half, the other two untouched.", "",
          "What the job printed:", "", "```", *[l[:160] for l in lines], "```", "",
          f"Exit code {done.returncode}. Tables written: {', '.join(written) if written else 'none'}.",
          "Result: " + ("the job stopped at its monitors task, and no silver or gold table was written." if ok else
                        "NOT as expected" + (f": silver or gold was written ({', '.join(built)})" if built else "") + ".")]
    (c.RESULTS / "job_defect_check.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md[2:]))
    if not ok and done.returncode != 0:
        print("\nThe end of what the job printed:\n" + said[-1500:])
    record("job_stops_on_the_defect", ok, "The job on the halved copy: " + ("stopped at monitors, nothing built" if ok else "did not stop as expected"))
    if not ok:
        raise SystemExit("The job did not stop at its monitors task on the halved copy.")
