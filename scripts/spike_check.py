"""Check the unexplained month-on-month jumps flagged by the data-quality step.

    python -m scripts.spike_check            # the three open cases
    python -m scripts.spike_check --dry-run  # show what would be fetched, no API calls

For each case (series, month) it:
  1. reads every flagged edition for that month from gold.gold_dq_volume_flags and
     splits the jump into its parts: the article itself, its redirects, former titles;
  2. for the article, and for the redirect that gained most if redirects carry the jump,
     fetches DAILY views from the first day of the month before to the last day of the
     month after (or the flagged month, if the next month is not complete):
       - agent=user, all-access                 (what the panel counts)
       - agent=user, desktop / mobile-web / mobile-app
       - agent=automated, all-access            (bots Wikimedia recognised; exists from 2020-05)
  3. writes the raw responses to data/research/spike_check/ (with .meta.json sidecars),
     the daily rows to research/results/spike_check_daily.csv, and a one-row-per-article
     summary to research/results/spike_check_summary.csv, and prints the summary.

Reading the summary: a jump made of one or two days, mostly on desktop, with little
change on mobile, is the usual mark of unrecognised automated traffic. A jump spread
over many days on mobile and desktop alike looks like people reading. Neither is proof.
"""
from __future__ import annotations

import argparse
import calendar
import csv
import hashlib
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")
from ingestion.common.http import PoliteClient  # noqa: E402
from ingestion.wikimedia.connector import pageviews_url, parse_pageviews  # noqa: E402
from pipelines.tasks import DATA, WAREHOUSE, connect_with_retry  # noqa: E402

CASES = [("Mr. Bean (1990)", "2018-07"), ("Little Britain (2003)", "2020-07"), ("Little Britain (2003)", "2026-11")]
VARIANTS = [("user", "all-access"), ("user", "desktop"), ("user", "mobile-web"),
            ("user", "mobile-app"), ("automated", "all-access")]
RAW = DATA / "research" / "spike_check"
OUT = ROOT / "research" / "results"


def month_bounds(ym: str, shift: int = 0) -> tuple[date, date]:
    y, m = map(int, ym.split("-"))
    m += shift
    y, m = y + (m - 1) // 12, (m - 1) % 12 + 1
    return date(y, m, 1), date(y, m, calendar.monthrange(y, m)[1])


def rows(con, sql, params=()):
    cur = con.execute(sql, params)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def included_redirects(qid: str, project: str) -> list[str]:
    """Same rule as dbt staging.stg_redirect_targets, read from the committed CSVs
    (the staging views point at the container's paths, so they cannot be queried here)."""
    corpus = ROOT / "research" / "corpus"
    overrides = set()
    if (corpus / "title_moves.csv").exists():
        with (corpus / "title_moves.csv").open(encoding="utf-8") as fh:
            overrides = {(m["qid"], m["project"], m["old"].replace(" ", "_")) for m in csv.DictReader(fh)
                         if m.get("status") == "override_excluded_redirect"}
    with (corpus / "redirect_targets.csv").open(encoding="utf-8") as fh:
        return sorted({r["redirect"].replace(" ", "_") for r in csv.DictReader(fh)
                       if r["qid"] == qid and r["project"] == project
                       and (r["included"] == "True" or (qid, project, r["redirect"].replace(" ", "_")) in overrides)})


def former_titles(qid: str, project: str, month: date) -> list[str]:
    """Date-bounded former titles still counted in or before `month` (same rule as gold)."""
    with (ROOT / "research" / "corpus" / "title_moves.csv").open(encoding="utf-8") as fh:
        return sorted({m["old"].replace(" ", "_") for m in csv.DictReader(fh)
                       if m["qid"] == qid and m["project"] == project and m["status"] == "date_bounded"
                       and date.fromisoformat(m["moved_at"][:10]).replace(day=1) >= month.replace(day=1) - timedelta(days=31)})


def targets(con, series: str, ym: str) -> list[dict]:
    """Flagged editions for the case, with the jump split into its parts and the
    article(s) to fetch daily."""
    start, _ = month_bounds(ym)
    prev, _ = month_bounds(ym, -1)
    flags = rows(con, """select qid, project, prev_views, views_total, ratio, direction
                         from gold.gold_dq_volume_flags where series_title = ? and period_start = ?""",
                 (series, start))
    out = []
    for f in flags:
        parts = {r["period_start"]: r for r in rows(con, """
            select period_start, views_article, views_redirects, views_former_titles
            from gold.gold_entity_attention_total_monthly
            where qid = ? and project = ? and period_start in (?, ?)""", (f["qid"], f["project"], prev, start))}
        a = rows(con, """select article from gold.gold_entity_attention_monthly
                         where qid = ? and project = ? limit 1""", (f["qid"], f["project"]))
        article = a[0]["article"] if a else None
        p0, p1 = parts.get(prev, {}), parts.get(start, {})
        d = {k: (p1.get(k) or 0) - (p0.get(k) or 0) for k in ("views_article", "views_redirects", "views_former_titles")}
        fetch = [("article", article)] if article else []
        if abs(d["views_redirects"]) > 0.3 * max(abs(f["views_total"] - f["prev_views"]), 1):
            reds = included_redirects(f["qid"], f["project"])
            r = []
            if reds:
                r = rows(con, """
                    select article, sum(case when period_start = ? then views else 0 end)
                                  - sum(case when period_start = ? then views else 0 end) as gain
                    from silver.silver_pageviews_monthly
                    where project = ? and article in (""" + ",".join("?" * len(reds)) + """)
                    group by 1 order by abs(gain) desc limit 1""", (start, prev, f["project"], *reds))
            if r:
                fetch.append(("redirect", r[0]["article"]))
        if abs(d["views_former_titles"]) > 0.3 * max(abs(f["views_total"] - f["prev_views"]), 1):
            # the article had another title then: fetch the former title(s) counted that month
            for t in former_titles(f["qid"], f["project"], start):
                fetch.append(("former title", t))
        out.append({**f, "series": series, "month": ym, "delta": d, "fetch": fetch})
    return out


def save_raw(res, name: str) -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    (RAW / f"{name}.json").write_bytes(res.body)
    meta = {"request_url": res.url, "status": res.status, "sha256": hashlib.sha256(res.body).hexdigest(),
            "fetched_at": datetime.now(timezone.utc).isoformat(), "source": "wikimedia_pageviews.pageviews"}
    (RAW / f"{name}.meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--case", help='only one case, e.g. "Little Britain (2003):2020-07"')
    args = ap.parse_args()
    global CASES
    if args.case:
        series, ym = args.case.rsplit(":", 1)
        CASES = [(series, ym)]

    con = connect_with_retry(WAREHOUSE, read_only=True)
    cases = [t for s, ym in CASES for t in targets(con, s, ym)]
    con.close()
    if not cases:
        con = connect_with_retry(WAREHOUSE, read_only=True)
        n = con.execute("select count(*) from gold.gold_dq_volume_flags").fetchone()[0]
        months = sorted({month_bounds(ym)[0] for _, ym in CASES})
        seen = con.execute("select distinct series_title, period_start from gold.gold_dq_volume_flags "
                           "where period_start in (" + ",".join("?" * len(months)) + ") order by 2, 1", months).fetchall()
        con.close()
        print(f"Warehouse: {WAREHOUSE}\nFlags in table: {n}. Flags in the case months:")
        for t, m in seen:
            print(f"  {m}  {t!r}")
        sys.exit("No flags matched the cases above.")

    print("Flagged editions and where the jump sits (change from the previous month):")
    for c in cases:
        d = c["delta"]
        print(f"  {c['series']:<15} {c['project']:<16} {c['month']}  {c['prev_views']:>9,} -> {c['views_total']:>9,}"
              f"  article {d['views_article']:+,}  redirects {d['views_redirects']:+,}  former {d['views_former_titles']:+,}")
    plan = [(c, kind, art, ag, ac) for c in cases for kind, art in c["fetch"] for ag, ac in VARIANTS]
    print(f"\n{len(plan)} API requests planned (1 per second).")
    if args.dry_run:
        for c, kind, art, ag, ac in plan:
            print(f"  {c['project']} {art} [{kind}] {ag}/{ac}")
        return

    client = PoliteClient(min_interval_s=1.0)
    today = date.today()
    daily, summary = [], []
    for c in cases:
        start, _ = month_bounds(c["month"], -1)
        end = month_bounds(c["month"], 1)[1]
        if end >= today:
            end = month_bounds(c["month"])[1]
        f0, f1 = month_bounds(c["month"])
        for kind, art in c["fetch"]:
            got = {}
            for ag, ac in VARIANTS:
                url = pageviews_url(c["project"], art, start, end, granularity="daily", access=ac, agent=ag)
                res = client.get(url)
                key = hashlib.sha256(url.encode()).hexdigest()[:16]
                if not res.ok:
                    print(f"  {c['project']} {art} {ag}/{ac}: HTTP {res.status} (no data)")
                    got[(ag, ac)] = {}
                    continue
                save_raw(res, key)
                got[(ag, ac)] = {r.period_start: r.views for r in parse_pageviews(res.body)}
                for d, v in sorted(got[(ag, ac)].items()):
                    daily.append({"series": c["series"], "flag_month": c["month"], "project": c["project"],
                                  "article": art, "role": kind, "agent": ag, "access": ac, "day": d.isoformat(), "views": v})

            def in_month(ag, ac, lo, hi):
                return {d: v for d, v in got[(ag, ac)].items() if lo <= d <= hi}
            prev = in_month("user", "all-access", *month_bounds(c["month"], -1))
            cur = in_month("user", "all-access", f0, f1)
            tot, ptot = sum(cur.values()), sum(prev.values())
            top = sorted(cur.items(), key=lambda kv: -kv[1])[:3]
            med = sorted(prev.values())[len(prev) // 2] if prev else None

            def share(ac, lo, hi):
                s = sum(in_month("user", ac, lo, hi).values())
                t = sum(in_month("user", "all-access", lo, hi).values())
                return round(s / t, 3) if t else None
            auto = sum(in_month("automated", "all-access", f0, f1).values())
            summary.append({
                "series": c["series"], "flag_month": c["month"], "project": c["project"], "article": art, "role": kind,
                "views_prev_month": ptot, "views_flag_month": tot,
                "prev_month_median_day": med,
                "peak_day": top[0][0].isoformat() if top else None, "peak_day_views": top[0][1] if top else None,
                "top3_days_share": round(sum(v for _, v in top) / tot, 3) if tot else None,
                "days_above_3x_prev_median": sum(1 for v in cur.values() if med and v > 3 * med),
                "desktop_share_prev": share("desktop", *month_bounds(c["month"], -1)),
                "desktop_share_flag": share("desktop", f0, f1),
                "automated_views_flag_month": auto if got[("automated", "all-access")] else None,
            })

    OUT.mkdir(parents=True, exist_ok=True)
    suffix = "" if not args.case else "_" + "".join(ch for ch in args.case if ch.isalnum())
    for name, data in ((f"spike_check_daily{suffix}.csv", daily), (f"spike_check_summary{suffix}.csv", summary)):
        if data:
            with (OUT / name).open("w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=list(data[0]))
                w.writeheader()
                w.writerows(data)
    print("\nSummary (user agent unless stated):")
    for s in summary:
        print(f"  {s['series']} | {s['project']} | {s['article']} [{s['role']}] | {s['flag_month']}")
        print(f"     month views {s['views_prev_month']:,} -> {s['views_flag_month']:,}; previous-month median day {s['prev_month_median_day']}")
        print(f"     peak {s['peak_day']} ({s['peak_day_views']}); top 3 days = {s['top3_days_share']} of the month; "
              f"{s['days_above_3x_prev_median']} days above 3x the old median")
        print(f"     desktop share {s['desktop_share_prev']} -> {s['desktop_share_flag']}; "
              f"automated agent views in flag month: {s['automated_views_flag_month']}")
    print(f"\nWrote {OUT / f'spike_check_summary{suffix}.csv'} and spike_check_daily{suffix}.csv ({len(daily)} rows); raw responses in {RAW}.")


if __name__ == "__main__":
    main()
