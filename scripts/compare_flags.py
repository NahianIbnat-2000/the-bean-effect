"""Compare the two volume-flag rules after transform_dag has rebuilt the warehouse.

    python -m scripts.compare_flags > flags_output.txt 2>&1

Prints how many series-edition-months each rule flags, how many both flag, the largest
flags only the 12-month baseline rule finds, and whether the June 2020 Little Britain
burst (missed by the month-on-month rule) is now flagged.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding="utf-8")
from pipelines.tasks import WAREHOUSE, connect_with_retry  # noqa: E402


def main() -> None:
    con = connect_with_retry(WAREHOUSE, read_only=True)
    if not con.execute("select count(*) from information_schema.tables where table_schema='gold' "
                       "and table_name='gold_dq_baseline_flags'").fetchone()[0]:
        sys.exit("gold.gold_dq_baseline_flags not found: trigger transform_dag in Airflow first.")
    k = "qid, project, period_start"
    n_mom = con.execute("select count(*) from gold.gold_dq_volume_flags").fetchone()[0]
    n_base = con.execute("select count(*) from gold.gold_dq_baseline_flags").fetchone()[0]
    both = con.execute(f"select count(*) from (select {k} from gold.gold_dq_volume_flags "
                       f"intersect select {k} from gold.gold_dq_baseline_flags)").fetchone()[0]
    print(f"Month-on-month rule (C4): {n_mom} flags")
    print(f"12-month baseline rule:   {n_base} flags")
    print(f"Flagged by both:          {both}")
    print(f"Only month-on-month:      {n_mom - both}")
    print(f"Only baseline:            {n_base - both}\n")

    print("Direction of baseline flags:")
    for d, n in con.execute("select direction, count(*) from gold.gold_dq_baseline_flags group by 1 order by 1").fetchall():
        print(f"  {d:<15} {n}")

    print("\nLargest 15 flags found only by the baseline rule (above baseline):")
    rows = con.execute(f"""
        select b.series_title, b.project, b.period_start, b.baseline, b.views_total, b.ratio
        from gold.gold_dq_baseline_flags b
        where b.direction = 'above_baseline'
          and ({k}) not in (select {k} from gold.gold_dq_volume_flags)
        order by b.views_total - b.baseline desc limit 15""").fetchall()
    for t, p, m, base, v, r in rows:
        print(f"  {t:<28} {p:<18} {m}  baseline {base:>10,.0f}  month {v:>10,}  x{r:.1f}")

    print("\nCheck: Little Britain, English, May-August 2020")
    for rule, table in (("month-on-month", "gold_dq_volume_flags"), ("baseline", "gold_dq_baseline_flags")):
        months = [r[0].isoformat()[:7] for r in con.execute(f"""
            select period_start from gold.{table}
            where series_title like 'Little Britain%' and project = 'en.wikipedia'
              and period_start between '2020-05-01' and '2020-08-01' order by 1""").fetchall()]
        print(f"  {rule:<15} flags: {', '.join(months) or 'none'}")
    con.close()


if __name__ == "__main__":
    main()
