"""Run the test suites and store their real outcomes for the report."""
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent / "test_results.json"

py = subprocess.run(["python3", "-m", "pytest", "-q", "tests"], cwd=ROOT, capture_output=True, text=True)
last = py.stdout.strip().splitlines()[-1]
passed = int(m.group(1)) if (m := re.search(r"(\d+) passed", last)) else 0
failed = int(m.group(1)) if (m := re.search(r"(\d+) failed", last)) else 0

env = {**os.environ, "BEAN_DATA_ROOT": str(ROOT / "data"),
       "BEAN_WAREHOUSE": str(ROOT / "data" / "warehouse" / "bean_effect.duckdb")}
dbt = subprocess.run(["dbt", "build", "--project-dir", "dbt", "--profiles-dir", "dbt"], cwd=ROOT,
                     capture_output=True, text=True, env=env)
done = [l for l in dbt.stdout.splitlines() if "Done." in l][-1]
dp = int(re.search(r"PASS=(\d+)", done).group(1))
de = int(re.search(r"ERROR=(\d+)", done).group(1))
res = {"pytest_summary": last, "pytest_passed": passed, "pytest_failed": failed,
       "dbt_summary": re.sub(r"\x1b\[[0-9;]*m", "", done).strip(), "dbt_pass": dp, "dbt_error": de}
OUT.write_text(json.dumps(res, indent=2))
print(res)
