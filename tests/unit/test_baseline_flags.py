"""The 12-month baseline flag catches a one-month burst that the month-on-month rule misses."""
from datetime import date
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]


def _model(name: str, src: str) -> str:
    sql = (ROOT / "dbt/models/gold" / f"{name}.sql").read_text(encoding="utf-8")
    return sql.replace("{{ ref('gold_entity_attention_total_monthly') }}", src)


def _panel(con, views):
    con.execute("create or replace table t (qid varchar, series_title varchar, cell varchar, project varchar, "
                "period_start date, views_total bigint)")
    for i, v in enumerate(views):
        y, m = divmod(i, 12)
        con.execute("insert into t values ('Q1', 'S', 'c', 'en.wikipedia', ?, ?)", [date(2019 + y, m + 1, 1), v])


def test_burst_month_is_flagged_by_baseline_and_return_by_month_on_month():
    con = duckdb.connect()
    views = [30_000] * 17 + [62_000 * 2] + [20_000] * 6   # month 18 (2020-06) is a burst; 2020-07 returns below normal
    _panel(con, views)
    base = {r[0] for r in con.execute(f"select period_start from ({_model('gold_dq_baseline_flags', 't')})").fetchall()}
    mom = {r[0] for r in con.execute(f"select period_start from ({_model('gold_dq_volume_flags', 't')})").fetchall()}
    assert date(2020, 6, 1) in base          # the burst itself
    assert date(2020, 6, 1) in mom and date(2020, 7, 1) in mom   # month-on-month: the burst and the return
    assert date(2020, 7, 1) not in base      # 20k against a 30k median is not a factor of 3


def test_needs_six_baseline_months_and_minimum_volume():
    con = duckdb.connect()
    _panel(con, [100] * 5 + [5_000])                       # only 5 baseline months
    assert con.execute(f"select count(*) from ({_model('gold_dq_baseline_flags', 't')})").fetchone()[0] == 0
    _panel(con, [100] * 12 + [900])                        # ratio 9 but under 1,000 views
    assert con.execute(f"select count(*) from ({_model('gold_dq_baseline_flags', 't')})").fetchone()[0] == 0


def test_missing_months_are_not_zero():
    con = duckdb.connect()
    _panel(con, [10_000] * 12 + [12_000])
    con.execute("delete from t where period_start between '2019-04-01' and '2019-09-01'")   # 6 months missing
    rows = con.execute(f"select baseline_months from ({_model('gold_dq_baseline_flags', 't')})").fetchall()
    assert rows == []                                       # nothing flagged; gaps are not treated as zero views
