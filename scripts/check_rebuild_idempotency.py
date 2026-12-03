"""Rebuild staging + dbt twice on the current real data and compare outputs."""
import hashlib
import json
import pathlib
import os
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
os.environ.setdefault("BEAN_DATA_ROOT", str(ROOT / "data"))
os.environ.setdefault("BEAN_WAREHOUSE", str(ROOT / "data" / "warehouse" / "bean_effect.duckdb"))
sys.path.insert(0, str(ROOT))
import duckdb  # noqa: E402
from pipelines.tasks import task_build_staging  # noqa: E402


def snap():
    con = duckdb.connect(str(ROOT / "data/warehouse/bean_effect.duckdb"), read_only=True)
    r = {t: con.execute(f"select count(*) from {t}").fetchone()[0]
         for t in ["silver.silver_pageviews_monthly", "silver.silver_article_map", "gold.gold_attention_coverage"]}
    r["sum_views"] = int(con.execute("select sum(views) from silver.silver_pageviews_monthly").fetchone()[0])
    con.close()
    r["staging_sha256"] = hashlib.sha256(b"".join(p.read_bytes() for p in sorted((ROOT / "data/staging").rglob("*.parquet")))).hexdigest()
    return r


runs = []
for i in (1, 2):
    task_build_staging(f"idem{i}")
    subprocess.run(["dbt", "build", "--project-dir", "dbt", "--profiles-dir", "dbt", "-q"], cwd=ROOT, check=True)
    runs.append(snap())
out = {"run1": runs[0], "run2": runs[1], "identical": runs[0] == runs[1]}
(ROOT / "data/pilot/idempotency.json").write_text(json.dumps(out, indent=2))
print(out["identical"], runs[1]["silver.silver_pageviews_monthly"])
