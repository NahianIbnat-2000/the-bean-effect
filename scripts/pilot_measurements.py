"""Compute Phase 1 pilot measurements from real artefacts only.

Reads: data/pilot/audit_*.jsonl, Bronze payloads/sidecars, staging Parquet.
Writes: data/pilot/measurements.json (and prints a summary).
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import polars as pl

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ingestion.wikimedia.connector import parse_pageviews  # noqa: E402

DATA = ROOT / "data"
WINDOW_START, WINDOW_END = date(2015, 7, 1), date(2026, 11, 1)


def months_between(a: date, b: date) -> int:
    return (b.year - a.year) * 12 + b.month - a.month + 1


def main() -> int:
    audit = pl.concat([pl.read_ndjson(p) for p in sorted((DATA / "pilot").glob("audit_*.jsonl"))])
    req = {
        "attempts": audit.height,
        "logical_requests": audit.select(["kind", "key"]).unique().height,
        "status_counts": {str(k): v for k, v in audit.group_by("status").len().rows()},
        "http_429_share_of_attempts": round(audit.filter(pl.col("status") == 429).height / audit.height, 4),
        "first_attempt_429_share": round(audit.filter((pl.col("attempt") == 1) & (pl.col("status") == 429)).height
                                         / audit.filter(pl.col("attempt") == 1).height, 4),
        "median_request_s": float(audit.filter(pl.col("status") == 200)["duration_s"].median()),
        "first_attempt_at": audit["started_at"].min(), "last_attempt_at": audit["started_at"].max(),
    }
    final = audit.sort("attempt").group_by(["kind", "key"]).last()
    req["logical_requests_ok"] = final.filter(pl.col("status") == 200).height
    req["logical_requests_failed"] = final.filter(pl.col("status") != 200).height
    t0 = pl.Series([req["first_attempt_at"]]).str.to_datetime(time_zone="UTC")[0]
    t1 = pl.Series([req["last_attempt_at"]]).str.to_datetime(time_zone="UTC")[0]
    req["elapsed_min"] = round((t1 - t0).total_seconds() / 60, 1)
    req["effective_s_per_logical_request"] = round((t1 - t0).total_seconds() / max(1, req["logical_requests_ok"]), 1)

    bronze = list((DATA / "bronze").rglob("*.json"))
    payloads = [p for p in bronze if not p.name.endswith(".meta.json")]
    storage = {
        "bronze_payload_files": len(payloads),
        "bronze_sidecar_files": len(bronze) - len(payloads),
        "bronze_bytes": sum(p.stat().st_size for p in bronze),
        "staging_parquet_bytes": sum(p.stat().st_size for p in (DATA / "staging").rglob("*.parquet")),
    }

    # pageview panel
    rows = []
    for p in (DATA / "bronze" / "wikimedia_pageviews" / "pageviews").rglob("*.json"):
        if p.name.endswith(".meta.json"):
            continue
        for r in parse_pageviews(p.read_bytes()):
            rows.append({"project": r.project, "article": r.article, "granularity": r.granularity,
                         "period_start": r.period_start, "views": r.views})
    pv = pl.DataFrame(rows)
    monthly = pv.filter(pl.col("granularity") == "monthly").unique(["project", "article", "period_start"])
    daily = pv.filter(pl.col("granularity") == "daily")
    expected = months_between(WINDOW_START, WINDOW_END)
    per_article = (monthly.group_by(["project", "article"])
                   .agg(pl.len().alias("months_observed"), pl.col("period_start").min().alias("first"),
                        pl.col("period_start").max().alias("last"), pl.col("views").sum().alias("total_views"))
                   .with_columns((pl.col("months_observed") / expected).round(4).alias("coverage_share"))
                   .sort(["project", "article"]))
    en = per_article.filter(pl.col("project") == "en.wikipedia")
    other = per_article.filter(pl.col("project") != "en.wikipedia")
    panel = {
        "window": [WINDOW_START.isoformat(), WINDOW_END.isoformat()], "months_in_window": expected,
        "monthly_rows": monthly.height, "articles": per_article.height,
        "language_editions": monthly["project"].n_unique(),
        "en_articles": en.height,
        "en_mean_coverage": round(float(en["coverage_share"].mean()), 4) if en.height else None,
        "en_articles_full_coverage": int((en["coverage_share"] >= 1.0).sum()) if en.height else 0,
        "non_en_articles": other.height,
        "non_en_mean_coverage": round(float(other["coverage_share"].mean()), 4) if other.height else None,
        "daily_first_day": daily["period_start"].min().isoformat() if daily.height else None,
        "daily_rows_2015H2": daily.height,
        "zero_view_months": int((monthly["views"] == 0).sum()),
        "per_article": per_article.with_columns(pl.col("first").cast(pl.Utf8), pl.col("last").cast(pl.Utf8)).to_dicts(),
    }

    # summaries and langlinks
    summ = []
    for meta_path in (DATA / "bronze" / "wikipedia_rest" / "summary").rglob("*.meta.json"):
        meta = json.loads(meta_path.read_text())
        body = json.loads(meta_path.with_name(meta_path.name.replace(".meta.json", ".json")).read_text())
        from urllib.parse import unquote
        req_title = unquote(meta["request_url"].split("/page/summary/")[1]).replace("_", " ")
        summ.append({"requested": req_title, "resolved": body.get("title"), "qid": body.get("wikibase_item"),
                     "type": body.get("type"), "redirected": req_title != body.get("title")})
    links = {}
    for p in (DATA / "bronze" / "wikipedia_rest" / "langlinks").rglob("*.json"):
        if p.name.endswith(".meta.json"):
            continue
        meta = json.loads(p.with_name(p.name.replace(".json", ".meta.json")).read_text())
        from urllib.parse import unquote
        links[unquote(meta["request_url"].split("/page/")[1].split("/links")[0]).replace("_", " ")] = len(json.loads(p.read_text()))

    # sizing from measured quantities
    editions_total = sum(links.values()) + len(links)  # +1 for English each
    sizing = {
        "anchor_entities": len(links), "editions_with_article_for_anchors": links,
        "theoretical_max_monthly_rows_anchors": editions_total * expected,
        "measured_rows_per_ok_request_monthly": round(monthly.height / max(1, per_article.height), 1),
        "projected_hours_for_anchor_panel_at_measured_rate":
            round(editions_total * req["effective_s_per_logical_request"] / 3600, 2),
    }
    out = {"requests": req, "storage": storage, "panel": panel, "summaries": summ, "sizing": sizing}
    (DATA / "pilot" / "measurements.json").write_text(json.dumps(out, indent=2, default=str))
    print(json.dumps({k: v for k, v in out.items() if k != "panel"} | {"panel": {k: v for k, v in panel.items() if k != "per_article"}}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
