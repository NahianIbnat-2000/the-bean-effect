"""Phase 3 C2-C4 on a SYNTHETIC warehouse."""
from datetime import date

import duckdb
import pytest

from quality.data_quality import run_checks


def _warehouse(latest_pv="2026-11-01", latest_tot="2026-11-01"):
    con = duckdb.connect()
    con.execute("create schema silver; create schema gold")
    con.execute(f"create table silver.silver_pageviews_monthly as select date '{latest_pv}' as period_start")
    con.execute(f"create table silver.silver_edition_totals_monthly as select date '{latest_tot}' as period_start")
    # 3 (series, edition) pairs active in the previous 12 months; 2 present in the latest month
    con.execute("""create table gold.gold_entity_attention_total_monthly as
        select * from (values ('Q1','en.wikipedia', date '2026-10-01', 500), ('Q1','en.wikipedia', date '2026-11-01', 400),
                              ('Q1','de.wikipedia', date '2026-10-01', 50),  ('Q1','de.wikipedia', date '2026-11-01', 60),
                              ('Q2','fr.wikipedia', date '2026-03-01', 9),
                              ('Q2','pl.wikipedia', date '2024-01-01', 9)) t(qid, project, period_start, views_total)""")
    con.execute("""create table gold.gold_dq_volume_flags as
        select * from (values ('Q1','en.wikipedia', date '2026-11-01'), ('Q1','en.wikipedia', date '2025-02-01'))
        t(qid, project, period_start)""")
    return con


def test_fresh_data_passes_and_completeness_is_reported():
    r = run_checks(_warehouse(), date(2026, 12, 6))
    assert r["status"] == "pass" and r["freshness_pageviews"]["lag_months"] == 0
    c = r["completeness_latest_month"]
    assert (c["pairs_active_prev_12m"], c["pairs_present"]) == (3, 2)  # pl last seen 2024: not active
    assert r["volume_flags"] == {"total": 2, "latest_month": 1}


def test_stale_data_fails_with_lag():
    r = run_checks(_warehouse(latest_pv="2026-10-01"), date(2026, 12, 6))
    assert r["status"] == "fail" and r["freshness_pageviews"]["lag_months"] == 1


def test_missing_edition_totals_fail():
    con = _warehouse()
    con.execute("delete from silver.silver_edition_totals_monthly")
    assert run_checks(con, date(2026, 12, 6))["freshness_edition_totals"]["status"] == "fail"


def test_strict_task_fails_red_but_manual_run_only_records(tmp_path, monkeypatch):
    import pipelines.tasks as tasks
    wh = tmp_path / "w.duckdb"
    src = _warehouse(latest_pv="2026-09-01")
    src.execute(f"attach '{wh}' as w")
    for s, t in [("silver", "silver_pageviews_monthly"), ("silver", "silver_edition_totals_monthly"),
                 ("gold", "gold_entity_attention_total_monthly"), ("gold", "gold_dq_volume_flags")]:
        src.execute(f"create schema if not exists w.{s}")
        src.execute(f"create table w.{s}.{t} as select * from {s}.{t}")
    src.close()
    monkeypatch.setattr(tasks, "DATA", tmp_path / "data")
    monkeypatch.setattr(tasks, "WAREHOUSE", wh)
    assert tasks.task_data_quality("manual", strict=False)["status"] == "fail"  # recorded, not raised
    with pytest.raises(RuntimeError, match="data not fresh"):
        tasks.task_data_quality("scheduled", strict=True)
    lines = (tmp_path / "data" / "ops" / "dq_results.jsonl").read_text().splitlines()
    assert len(lines) == 2
