"""Phase 2, step 6b: classify redirects and build the blind review sheet.

    python -m scripts.phase2_redirect_review [--min-views 1000] [--force]

Needs: research/corpus/redirect_targets.csv and a warehouse that already holds
the redirect pageviews (step 6a + ingestion + transform). Makes one Wikidata
request (labels and aliases of the 14 series).

Writes
  data/review/redirect_sheet.csv                  blind sheet to code (no views)
  research/corpus/redirect_classification.csv     every redirect, status, views
  research/corpus/redirect_sheet_meta.json        seed, thresholds, counts
Do not open redirect_classification.csv until the sheet is coded.
"""
from __future__ import annotations

import argparse
import csv
import json
import secrets
import sys
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")  # Windows: keep non-Latin titles printable
from compliance.decision import enforce  # noqa: E402
from compliance.registry import load_registry  # noqa: E402
from ingestion.common.bronze import write_bronze  # noqa: E402
from ingestion.common.http import PoliteClient  # noqa: E402
from pipelines.tasks import WAREHOUSE, connect_with_retry  # noqa: E402
from research.redirect_review import REVIEW_SHARE, SHEET_COLUMNS, build_sheet, classify, series_names  # noqa: E402

CORPUS = ROOT / "research" / "corpus"
REDIRECTS = CORPUS / "redirect_targets.csv"
PANEL = CORPUS / "panel_targets.csv"
CLASSIFIED = CORPUS / "redirect_classification.csv"
META = CORPUS / "redirect_sheet_meta.json"
SHEET = ROOT / "data" / "review" / "redirect_sheet.csv"
API = "https://www.wikidata.org/w/api.php"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-views", type=int, default=1000)
    ap.add_argument("--force", action="store_true", help="overwrite an existing sheet")
    a = ap.parse_args()
    if SHEET.exists() and not a.force:
        print(f"{SHEET.relative_to(ROOT)} already exists; it may hold your codes. Use --force to rebuild it.")
        return 1

    redirects = list(csv.DictReader(REDIRECTS.open(encoding="utf-8")))
    panel = list(csv.DictReader(PANEL.open(encoding="utf-8")))
    articles = defaultdict(list)
    for t in panel:
        articles[t["qid"]].append(t["article"])

    reg = load_registry()
    enforce(reg, "wikidata", "entities", "ingest")
    client = PoliteClient(min_interval_s=2.0, base_backoff_s=20, max_attempts=4, timeout_s=60)
    run_id = datetime.now(timezone.utc).strftime("rdnames_%Y%m%dT%H%M%SZ_") + uuid.uuid4().hex[:6]
    res = client.get(API, params={"action": "wbgetentities", "ids": "|".join(sorted(articles)),
                                  "props": "labels|aliases", "format": "json"})
    if not res.ok:
        last = res.records[-1] if res.records else None
        print(f"Wikidata entity API failed: HTTP {res.status}, error {last.error if last else 'unknown'}")
        return 1
    write_bronze(ROOT / "data", "wikidata", "entities", "series_names", res.body, res.url[:200], res.status,
                 run_id, reg.category("wikidata", "entities").policy_version, extra={"data_category": "entities"})
    ents = json.loads(res.body).get("entities", {})
    names = {q: series_names(ents.get(q, {}), arts) for q, arts in articles.items()}

    con = connect_with_retry(WAREHOUSE, read_only=True)
    views = {(p, a_): int(v) for p, a_, v in con.execute(
        "select project, article, sum(views) from silver.silver_pageviews_monthly group by 1, 2").fetchall()}
    con.close()
    series_views = defaultdict(int)
    for t in panel:
        series_views[t["qid"]] += views.get((t["project"], t["article"].replace(" ", "_")), 0)

    classified = classify(redirects, names, views, a.min_views, series_views)
    seed = secrets.randbelow(10**9)
    sheet = build_sheet(classified, seed)

    SHEET.parent.mkdir(parents=True, exist_ok=True)
    with SHEET.open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=SHEET_COLUMNS)
        w.writeheader()
        w.writerows(sheet)
    cols = ["qid", "title", "cell", "project", "target_article", "redirect", "match_basis", "status", "views_total"]
    with CLASSIFIED.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(classified, key=lambda r: (r["title"], -r["views_total"])))
    n = {s: sum(1 for r in classified if r["status"] == s) for s in ("auto_variant", "review", "auto_minor_excluded")}
    v = {s: sum(r["views_total"] for r in classified if r["status"] == s) for s in n}
    META.write_text(json.dumps({"seed": seed, "min_views": a.min_views, "review_share": REVIEW_SHARE,
                                "built_at": datetime.now(timezone.utc).isoformat(), "counts": n,
                                "wikidata_run_id": run_id}, indent=2), encoding="utf-8")
    print(f"{len(classified)} whole-article redirects classified:")
    print(f"   auto_variant          {n['auto_variant']:>5}  (name matches the series; included)")
    print(f"   review                {n['review']:>5}  -> {SHEET.relative_to(ROOT)}")
    print(f"   auto_minor_excluded   {n['auto_minor_excluded']:>5}  (no name match, < {a.min_views} views)")
    tot = sum(v.values()) or 1
    print(f"Views dropped by the minor rule: {v['auto_minor_excluded']:,} "
          f"({100 * v['auto_minor_excluded'] / tot:.1f}% of all redirect views)")
    print(f"Sheet seed {seed}. Code every row, then: python -m scripts.phase2_apply_redirect_review")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
