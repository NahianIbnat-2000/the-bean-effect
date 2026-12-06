"""Phase 3, criterion E2: reliability report generated from run records only.

    python -m scripts.reliability_report

Reads data/ops/runs.jsonl (one record per task execution), data/ops/dq_results.jsonl,
data/ops/quarantine.jsonl and the newest docs/benchmarks/phase3_benchmark_*.json, and
writes docs/reliability/reliability_report.md and .json. No number is typed by hand.
Benchmark runs (run ids starting `bench_`) are reported separately from pipeline runs.
"""
from __future__ import annotations

import json
import statistics
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")
from pipelines.tasks import DATA  # noqa: E402

OUT = ROOT / "docs" / "reliability"


def _jsonl(p: Path) -> list[dict]:
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def _q(values: list[float], q: float) -> float | None:
    if not values:
        return None
    v = sorted(values)
    return round(v[min(len(v) - 1, int(round(q * (len(v) - 1))))], 2)


def build(data_root: Path) -> dict:
    runs = _jsonl(data_root / "ops" / "runs.jsonl")
    groups = defaultdict(list)
    for r in runs:
        kind = "benchmark" if str(r.get("run_id", "")).startswith("bench") else "pipeline"
        groups[(kind, r.get("dag_id"), r.get("task_id"))].append(r)
    tasks = []
    for (kind, dag, task), rs in sorted(groups.items(), key=lambda x: (x[0][0] != "pipeline", str(x[0][1]), str(x[0][2]))):
        status = defaultdict(int)
        for r in rs:
            status[r.get("status", "unknown")] += 1
        done = [r for r in rs if r.get("status") in ("success", "failed", "interrupted")]
        dur = [float(r["duration_s"]) for r in done if r.get("duration_s") is not None]
        req = sum(int(r.get("http_requests") or 0) for r in rs)
        ret = sum(int(r.get("http_retries") or 0) for r in rs)
        errors = defaultdict(int)
        for r in rs:
            if r.get("error_class"):
                errors[r["error_class"]] += 1
        tasks.append({
            "kind": kind, "dag_id": dag, "task_id": task, "executions": len(rs),
            "success": status["success"], "failed": status["failed"], "interrupted": status["interrupted"],
            "never_closed": status["running"],
            "success_rate": round(status["success"] / len(done), 4) if done else None,
            "duration_median_s": round(statistics.median(dur), 2) if dur else None,
            "duration_p90_s": _q(dur, 0.9), "duration_max_s": round(max(dur), 2) if dur else None,
            "http_requests": req, "http_retries": ret, "retry_rate": round(ret / req, 4) if req else None,
            "rows_out": sum(int(r.get("records_out") or 0) for r in rs if r.get("status") == "success"),
            "error_classes": dict(errors),
            "first": min((r.get("started_at") for r in rs if r.get("started_at")), default=None),
            "last": max((r.get("started_at") for r in rs if r.get("started_at")), default=None),
        })
    dq = _jsonl(data_root / "ops" / "dq_results.jsonl")
    quarantine = _jsonl(data_root / "ops" / "quarantine.jsonl")
    benches = sorted((ROOT / "docs" / "benchmarks").glob("phase3_benchmark_*.json"))
    bench = json.loads(benches[-1].read_text(encoding="utf-8")) if benches else None
    return {"generated_at": datetime.now(timezone.utc).isoformat(), "run_records": len(runs), "tasks": tasks,
            "dq_runs": len(dq), "dq_failed_runs": sum(1 for d in dq if d.get("status") != "pass"),
            "dq_latest": dq[-1] if dq else None, "quarantined_files": len(quarantine),
            "benchmark_file": benches[-1].name if benches else None,
            "benchmark": {k: bench.get(k) for k in ("A1_idempotent", "A1_strict_bit_exact", "A1_numeric_equal",
                                                "A1_definition", "A1_bit_exact_differing_tables", "A1_numeric_comparison",
                                                "A2_noop", "full_rebuild_total_s", "full_rebuild_staging_s",
                                                "full_rebuild_dbt_build_s", "incremental_noop_s", "machine")}
            if bench else None}


def to_markdown(r: dict) -> str:
    f = lambda v: "–" if v is None else str(v)  # noqa: E731
    pct = lambda v: "–" if v is None else f"{v:.1%}"  # noqa: E731
    L = ["# Reliability report", "",
         f"Generated {r['generated_at'][:19]} UTC by `scripts/reliability_report.py` from {r['run_records']} run records "
         "in `data/ops/runs.jsonl`. Every number below is computed from those records; none is typed by hand.", "",
         "## Pipeline tasks", "",
         "| DAG | Task | Runs | Success | Failed | Interrupted | Never closed | Success rate | Median s | p90 s | Max s | HTTP requests | Retry rate | Errors |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for t in r["tasks"]:
        if t["kind"] != "pipeline":
            continue
        L.append(f"| {t['dag_id']} | {t['task_id']} | {t['executions']} | {t['success']} | {t['failed']} | {t['interrupted']} | "
                 f"{t['never_closed']} | {pct(t['success_rate'])} | {f(t['duration_median_s'])} | {f(t['duration_p90_s'])} | "
                 f"{f(t['duration_max_s'])} | {t['http_requests']} | {pct(t['retry_rate'])} | "
                 f"{', '.join(f'{k} ({v})' for k, v in t['error_classes'].items()) or '–'} |")
    L += ["", "Failed and interrupted runs are kept in the record: they are the history of incidents found and fixed "
          "(see `docs/governance/phase3_notes.md`). *Never closed* counts records written before 2026-12-06, when a killed "
          "run could not yet record itself as interrupted.", "",
          "## Data quality", "",
          f"- Data-quality runs recorded: {r['dq_runs']} ({r['dq_failed_runs']} not passing)."]
    d = r["dq_latest"]
    if d:
        L += [f"- Latest ({d.get('checked_on')}): freshness of pageviews **{d['freshness_pageviews']['status']}** "
              f"(latest month {d['freshness_pageviews']['latest']}), edition totals **{d['freshness_edition_totals']['status']}**.",
              f"- Completeness of {d.get('completeness_latest_month', {}).get('month')}: "
              f"{d.get('completeness_latest_month', {}).get('pairs_present')} of "
              f"{d.get('completeness_latest_month', {}).get('pairs_active_prev_12m')} active series-edition pairs.",
              f"- Volume flags (month-on-month change above ×3): {d.get('volume_flags', {}).get('total')} in total, "
              f"{d.get('volume_flags', {}).get('latest_month')} in the latest month."]
    L += [f"- Bronze files quarantined as corrupt: {r['quarantined_files']}.", "", "## Benchmarks", ""]
    b = r["benchmark"]
    if b:
        m = b["machine"]
        L += [f"From `docs/benchmarks/{r['benchmark_file']}`.", "",
              f"- Machine: {m['platform']}, {m['cpus']} CPUs, {m['memory_gb_visible']} GB visible; Python {m['python']}, "
              f"DuckDB {m['duckdb']}, {m['dbt']}. Bronze: {m['bronze_files']} files, {m['bronze_mb']} MB.",
              f"- Full rebuild (Bronze → staging → dbt build with all tests): median **{b['full_rebuild_total_s']['median']} s** "
              f"(range {b['full_rebuild_total_s']['min']}–{b['full_rebuild_total_s']['max']}, n = {b['full_rebuild_total_s']['n']}); "
              f"staging {b['full_rebuild_staging_s']['median']} s, dbt {b['full_rebuild_dbt_build_s']['median']} s.",
              f"- Incremental run with nothing new: median **{b['incremental_noop_s']['median']} s** "
              f"(range {b['incremental_noop_s']['min']}–{b['incremental_noop_s']['max']}).",
              f"- A1 idempotency, as pre-registered (bit-identical tables): **{'pass' if b.get('A1_strict_bit_exact') else 'fail'}**. "
              f"Tables differing in the last bits of floating-point values: {', '.join(b['A1_bit_exact_differing_tables'] or []) or 'none'}. "
              f"Value by value, with floating-point columns within 1e-9 relative: **{'pass' if b.get('A1_numeric_equal') else 'fail'}** "
              f"(largest relative difference "
              f"{max((d.get('max_relative_float_diff', 0) for ds in (b.get('A1_numeric_comparison') or {}).values() for d in ds), default=0):.1e}).",
              f"- A2 incremental no-op: **{'pass' if b['A2_noop'] else 'fail'}**."]
    else:
        L.append("No benchmark file yet: run `scripts/phase3_benchmark.py`.")
    return "\n".join(L) + "\n"


def main() -> int:
    r = build(DATA)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "reliability_report.json").write_text(json.dumps(r, indent=2), encoding="utf-8")
    (OUT / "reliability_report.md").write_text(to_markdown(r), encoding="utf-8")
    print(to_markdown(r))
    print(f"Saved {(OUT / 'reliability_report.md').relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
