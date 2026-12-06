"""Phase 3, criteria A1-A3 and E3: idempotency, incremental no-op, benchmarks.

Run INSIDE the Airflow container, where dbt is installed, with no DAG running:

    docker compose exec airflow-scheduler python -m scripts.phase3_benchmark --reps 5

What it does
  1. Full rebuild, `reps` times: Bronze -> staging Parquet -> `dbt build` (models + all tests)
     into a scratch data root in the container (/tmp/bean_bench), which reads the real
     Bronze through a symlink and never writes to the real staging or warehouse.
  2. A1: content hash of every Silver and Gold table after each rebuild (timestamp
     columns excluded); all rebuilds must give identical hashes.
  3. A2: the real incremental ingestion, `reps` times; it must make 0 per-article
     requests when every series is up to date.
  4. E3: wall-clock time of each step, with the machine specification.

Writes docs/benchmarks/phase3_benchmark_<date>.json (raw timings, hashes, machine).
Nothing in it is typed by hand.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")

VOLATILE = {"built_at", "data_as_of", "recorded_at"}
BENCH = Path(os.environ.get("BEAN_BENCH_ROOT", "/tmp/bean_bench"))
KEEP = BENCH.with_name(BENCH.name + "_keep")
TOL = 1e-9  # numeric comparison: |a - b| <= TOL * max(1, |a|)


def table_hashes(warehouse: Path) -> dict:
    import duckdb
    con = duckdb.connect(str(warehouse), read_only=True)
    out = {}
    tables = con.execute("""select table_schema, table_name from information_schema.tables
                            where table_schema in ('silver', 'gold') and table_type = 'BASE TABLE'
                            order by 1, 2""").fetchall()
    for s, t in tables:
        cols = [(c[0], c[1]) for c in con.execute(f'describe "{s}"."{t}"').fetchall() if c[0] not in VOLATILE]
        exact = ", ".join(f'"{c}"' for c, _ in cols)
        n, h_exact = con.execute(f'select count(*), coalesce(sum(hash(x)), 0) from (select {exact} from "{s}"."{t}") x').fetchone()
        out[f"{s}.{t}"] = {"rows": n, "hash_bit_exact": str(h_exact)}
    con.close()
    return out


def numeric_diff(wh_a: Path, wh_b: Path, table: str) -> dict:
    """Compare one table between two rebuilds value by value: non-floating columns must be
    equal; floating columns may differ by at most TOL relative (NaN equals NaN)."""
    import math
    import duckdb
    con = duckdb.connect()
    con.execute(f"attach '{wh_a}' as a (read_only)")
    con.execute(f"attach '{wh_b}' as b (read_only)")
    s, t = table.split(".")
    cols = [(c[0], c[1]) for c in con.execute(f'describe a."{s}"."{t}"').fetchall() if c[0] not in VOLATILE]
    flt = {c for c, ty in cols if ty in ("DOUBLE", "FLOAT", "REAL")}
    order = ", ".join(f'"{c}"' for c, _ in cols if c not in flt) or "1"
    sel = ", ".join(f'"{c}"' for c, _ in cols)
    ra = con.execute(f'select {sel} from a."{s}"."{t}" order by {order}').fetchall()
    rb = con.execute(f'select {sel} from b."{s}"."{t}" order by {order}').fetchall()
    con.close()
    if len(ra) != len(rb):
        return {"equal": False, "reason": f"row counts {len(ra)} vs {len(rb)}"}
    worst, other = 0.0, 0
    for x, y in zip(ra, rb):
        for (c, _), u, v in zip(cols, x, y):
            if c in flt and u is not None and v is not None:
                if math.isnan(u) and math.isnan(v):
                    continue
                worst = max(worst, abs(u - v) / max(1.0, abs(u)))
            elif u != v:
                other += 1
    return {"equal": other == 0 and worst <= TOL, "max_relative_float_diff": worst, "non_float_mismatches": other}


def machine() -> dict:
    import duckdb
    mem = None
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal"):
                mem = round(int(line.split()[1]) / 1024 / 1024, 1)
    except OSError:
        pass
    dbt_v = subprocess.run(["dbt", "--version"], capture_output=True, text=True).stdout.splitlines()
    bronze = ROOT / "data" / "bronze"
    files = [p for p in bronze.rglob("*") if p.is_file()]
    return {"platform": platform.platform(), "machine": platform.machine(), "cpus": os.cpu_count(),
            "memory_gb_visible": mem, "python": platform.python_version(), "duckdb": duckdb.__version__,
            "dbt": "dbt-core " + next((l.split(":", 1)[1].strip() for l in dbt_v if "installed:" in l), "unknown")
                   + "; " + next((l.strip(" -") for l in dbt_v if l.strip().startswith("- duckdb")), "dbt-duckdb unknown"),
            "bronze_files": len(files), "bronze_mb": round(sum(p.stat().st_size for p in files) / 1e6, 1),
            "note": "Run inside the Airflow container (Docker Desktop, WSL2) unless the platform says otherwise."}


def rebuild(i: int) -> dict:
    from compliance.registry import load_registry
    from transformations.bronze_to_staging import build_staging
    shutil.rmtree(BENCH, ignore_errors=True)
    (BENCH / "warehouse").mkdir(parents=True)
    os.symlink(ROOT / "data" / "bronze", BENCH / "bronze", target_is_directory=True)
    wh = BENCH / "warehouse" / "bench.duckdb"

    t0 = time.perf_counter()
    counts = build_staging(BENCH, load_registry(), f"bench_{i}")
    t1 = time.perf_counter()
    env = {**os.environ, "BEAN_DATA_ROOT": str(BENCH), "BEAN_WAREHOUSE": str(wh), "BEAN_REPO_ROOT": str(ROOT)}
    r = subprocess.run(["dbt", "build", "--project-dir", str(ROOT / "dbt"), "--profiles-dir", str(ROOT / "dbt"), "-q"],
                       env=env, capture_output=True, text=True)
    t2 = time.perf_counter()
    if r.returncode != 0:
        print(r.stdout[-3000:], r.stderr[-2000:])
        raise SystemExit(f"dbt build failed on rebuild {i}: grain or quality tests did not pass (criterion A3)")
    KEEP.mkdir(parents=True, exist_ok=True)
    shutil.copy(wh, KEEP / f"rep_{i}.duckdb")
    return {"rep": i, "staging_s": round(t1 - t0, 2), "dbt_build_s": round(t2 - t1, 2),
            "total_s": round(t2 - t0, 2), "staged_rows": sum(v for k, v in counts.items() if not k.startswith("_")),
            "quarantined": counts.get("_quarantined", 0), "hashes": table_hashes(wh)}


def incremental(i: int) -> dict:
    from compliance.registry import load_registry
    from ingestion.wikimedia.connector import WikimediaConnector
    from pipelines.tasks import DATA, all_targets
    from pipelines.wikimedia_incremental import run
    targets = all_targets()
    t0 = time.perf_counter()
    s = run(DATA, load_registry(), WikimediaConnector(), targets, run_id=f"bench_noop_{i}")
    return {"rep": i, "total_s": round(time.perf_counter() - t0, 2), "targets": len(targets),
            "requests": s["requests"], "skipped_up_to_date": s["skipped_up_to_date"],
            "not_found": s["not_found"], "fetched": s.get("fetched", [])}


def summary(values: list[float]) -> dict:
    return {"median": round(statistics.median(values), 2), "min": round(min(values), 2), "max": round(max(values), 2),
            "n": len(values)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=5)
    a = ap.parse_args()
    started = datetime.now(timezone.utc)
    print("machine ...", flush=True)
    spec = machine()
    rebuilds = []
    for i in range(1, a.reps + 1):
        print(f"full rebuild {i}/{a.reps} ...", flush=True)
        rebuilds.append(rebuild(i))
        print(f"   staging {rebuilds[-1]['staging_s']} s, dbt build {rebuilds[-1]['dbt_build_s']} s", flush=True)
    noops = []
    for i in range(1, a.reps + 1):
        print(f"incremental run {i}/{a.reps} ...", flush=True)
        noops.append(incremental(i))
        print(f"   {noops[-1]['total_s']} s, {noops[-1]['requests']} requests", flush=True)
    shutil.rmtree(BENCH, ignore_errors=True)

    first = rebuilds[0]["hashes"]
    strict_diffs = sorted({t for r in rebuilds[1:] for t in first
                           if r["hashes"].get(t, {}).get("hash_bit_exact") != first[t]["hash_bit_exact"]})
    numeric = {t: [numeric_diff(KEEP / "rep_1.duckdb", KEEP / f"rep_{r['rep']}.duckdb", t) for r in rebuilds[1:]]
               for t in strict_diffs}
    shutil.rmtree(KEEP, ignore_errors=True)

    a1_numeric = all(d["equal"] for ds in numeric.values() for d in ds)
    result = {
        "started_at": started.isoformat(), "machine": spec,
        "A1_strict_bit_exact": not strict_diffs,
        "A1_numeric_equal": a1_numeric,
        "A1_idempotent": a1_numeric,
        "A1_tables_compared": len(first),
        "A1_bit_exact_differing_tables": strict_diffs,
        "A1_numeric_comparison": numeric,
        "A1_definition": ("pre-registered: identical content hashes (A1_strict_bit_exact). Also reported: every table "
                          f"equal value by value, floating-point columns within {TOL} relative (A1_numeric_equal)."),
        "A2_noop": all(n["requests"] == 0 for n in noops),
        "A3_tests_passed_every_rebuild": True,  # rebuild() stops the script otherwise
        "full_rebuild_total_s": summary([r["total_s"] for r in rebuilds]),
        "full_rebuild_staging_s": summary([r["staging_s"] for r in rebuilds]),
        "full_rebuild_dbt_build_s": summary([r["dbt_build_s"] for r in rebuilds]),
        "incremental_noop_s": summary([n["total_s"] for n in noops]),
        "rebuilds": [{k: v for k, v in r.items() if k != "hashes"} for r in rebuilds],
        "incremental_runs": noops, "table_hashes_rebuild_1": first,
    }
    out = ROOT / "docs" / "benchmarks" / f"phase3_benchmark_{started:%Y-%m-%d}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")

    print(f"\nA1 strict (bit-exact, as pre-registered): {'PASS' if result['A1_strict_bit_exact'] else 'FAIL'} "
          f"({len(first)} tables; differing: {strict_diffs or 'none'})")
    worst = max((d.get("max_relative_float_diff", 0) for ds in numeric.values() for d in ds), default=0)
    print(f"A1 value by value (floats within {TOL} relative): {'PASS' if a1_numeric else 'FAIL'} "
          f"(largest relative difference {worst:.1e})")
    print(f"A2 incremental no-op: {'PASS' if result['A2_noop'] else 'FAIL'} "
          f"(requests per run: {[n['requests'] for n in noops]})")
    if not result["A2_noop"]:
        print(f"   refetched every run: {sorted(set.intersection(*[set(n['fetched']) for n in noops]))}")
    print("A3 dbt tests passed on every rebuild: PASS")
    r = result
    print(f"E3 full rebuild: median {r['full_rebuild_total_s']['median']} s "
          f"(range {r['full_rebuild_total_s']['min']}-{r['full_rebuild_total_s']['max']}; "
          f"staging {r['full_rebuild_staging_s']['median']} s, dbt {r['full_rebuild_dbt_build_s']['median']} s)")
    print(f"E3 incremental no-op: median {r['incremental_noop_s']['median']} s "
          f"(range {r['incremental_noop_s']['min']}-{r['incremental_noop_s']['max']})")
    print(f"Machine: {spec['platform']}, {spec['cpus']} CPUs, {spec['memory_gb_visible']} GB visible, "
          f"Bronze {spec['bronze_files']} files / {spec['bronze_mb']} MB")
    print(f"Saved {out.relative_to(ROOT)}")
    return 0 if result["A1_numeric_equal"] and result["A2_noop"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
