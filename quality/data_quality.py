"""Data-quality checks run after dbt (Phase 3, criteria C2-C4).

C2 freshness   : latest month in Silver pageviews (and edition totals) vs the
                 last complete calendar month on the run date.
C3 completeness: among panel (series, edition) pairs with views in the 12 months
                 before the latest month, the share that has a row in the latest
                 month. Reported, not thresholded: the API omits months with no
                 recorded views, so small editions legitimately have gaps.
C4 volume flags: count of rows in gold.gold_dq_volume_flags for the latest month
                 and in total. Reported, not failed.

Results are appended to data/ops/dq_results.jsonl, one JSON object per run.
"""
from __future__ import annotations

import json
from datetime import date, datetime, timezone
from pathlib import Path

from pipelines.wikimedia_incremental import last_complete_month

DQ_LOG = Path("ops") / "dq_results.jsonl"


def _months_between(a: date, b: date) -> int:
    return (b.year - a.year) * 12 + (b.month - a.month)


def run_checks(con, today: date) -> dict:
    expected = last_complete_month(today)
    latest_pv = con.execute("select max(period_start) from silver.silver_pageviews_monthly").fetchone()[0]
    latest_tot = con.execute("select max(period_start) from silver.silver_edition_totals_monthly").fetchone()[0]

    def fresh(latest):
        if latest is None:
            return {"latest": None, "expected": expected.isoformat(), "lag_months": None, "status": "fail"}
        lag = _months_between(latest, expected)
        return {"latest": latest.isoformat(), "expected": expected.isoformat(), "lag_months": lag,
                "status": "pass" if lag <= 0 else "fail"}

    out = {"checked_on": today.isoformat(),
           "freshness_pageviews": fresh(latest_pv),
           "freshness_edition_totals": fresh(latest_tot)}

    if latest_pv is not None:
        row = con.execute("""
            with recent as (
                select distinct qid, project from gold.gold_entity_attention_total_monthly
                where period_start >= ?::date - interval 12 month and period_start < ?::date and views_total > 0
            ),
            latest as (
                select distinct qid, project from gold.gold_entity_attention_total_monthly
                where period_start = ?::date
            )
            select count(*), count(l.qid) from recent r
            left join latest l on l.qid = r.qid and l.project = r.project
        """, [latest_pv, latest_pv, latest_pv]).fetchone()
        out["completeness_latest_month"] = {"month": latest_pv.isoformat(), "pairs_active_prev_12m": row[0],
                                            "pairs_present": row[1],
                                            "share": round(row[1] / row[0], 4) if row[0] else None}
        flags = con.execute("""select count(*), count(*) filter (where period_start = ?::date)
                               from gold.gold_dq_volume_flags""", [latest_pv]).fetchone()
        out["volume_flags"] = {"total": flags[0], "latest_month": flags[1]}
        has_baseline = con.execute("""select count(*) from information_schema.tables
                                      where table_schema = 'gold' and table_name = 'gold_dq_baseline_flags'""").fetchone()[0]
        if has_baseline:  # added Dec 2026; older warehouses do not have it
            b = con.execute("""select count(*), count(*) filter (where period_start = ?::date)
                               from gold.gold_dq_baseline_flags""", [latest_pv]).fetchone()
            out["baseline_flags"] = {"total": b[0], "latest_month": b[1]}
    out["status"] = "pass" if all(out[k]["status"] == "pass"
                                  for k in ("freshness_pageviews", "freshness_edition_totals")) else "fail"
    return out


def write_result(data_root: Path, result: dict, run_id: str) -> None:
    p = Path(data_root) / DQ_LOG
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({**result, "run_id": run_id,
                             "recorded_at": datetime.now(timezone.utc).isoformat()}, sort_keys=True) + "\n")
