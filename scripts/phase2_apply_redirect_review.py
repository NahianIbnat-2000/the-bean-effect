"""Phase 2, step 6c: apply the coded redirect sheet.

    python -m scripts.phase2_apply_redirect_review

Validates data/review/redirect_sheet.csv, rewrites the `included` flag in
research/corpus/redirect_targets.csv (adding `redirect_class`), keeps the codes
in research/corpus/redirect_review_results.csv, and prints the effect per
series plus a rename check for large redirects. Then re-run transform_dag.
"""
from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")  # Windows: keep non-Latin titles printable
from pipelines.tasks import WAREHOUSE, connect_with_retry  # noqa: E402
from research.redirect_review import SHEET_COLUMNS, apply, validate  # noqa: E402

CORPUS = ROOT / "research" / "corpus"
REDIRECTS = CORPUS / "redirect_targets.csv"
CLASSIFIED = CORPUS / "redirect_classification.csv"
RESULTS = CORPUS / "redirect_review_results.csv"
SHEET = ROOT / "data" / "review" / "redirect_sheet.csv"
RENAME_CHECK_SHARE = 0.10


def main() -> int:
    sheet = list(csv.DictReader(SHEET.open(encoding="utf-8-sig")))
    errs = validate(sheet)
    if errs:
        print(f"{len(errs)} rows need fixing:")
        for e in errs:
            print(f"   item {e.item_no} ({e.redirect}): {e.problem}")
        return 1
    redirects = list(csv.DictReader(REDIRECTS.open(encoding="utf-8")))
    classified = list(csv.DictReader(CLASSIFIED.open(encoding="utf-8")))
    for c in classified:
        c["views_total"] = int(c["views_total"])
    final = apply(redirects, classified, sheet)

    cols = ["qid", "title", "cell", "project", "target_article", "redirect", "section_redirect",
            "redirect_class", "included"]
    with REDIRECTS.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(final)
    with RESULTS.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=SHEET_COLUMNS)
        w.writeheader()
        w.writerows(sheet)

    views = {(c["qid"], c["project"], c["redirect"]): c["views_total"] for c in classified}
    per = defaultdict(lambda: defaultdict(int))
    for r in final:
        v = views.get((r["qid"], r["project"], r["redirect"]), 0)
        per[r["title"]]["in" if r["included"] else "out"] += v
        if not r["included"] and r["redirect_class"] != "section":
            per[r["title"]][r["redirect_class"]] += v
    print("Redirect views kept / dropped per series:")
    for t in sorted(per):
        d = per[t]
        why = ", ".join(f"{k} {v:,}" for k, v in sorted(d.items()) if k not in ("in", "out") and v)
        print(f"   {t:<36} kept {d['in']:>10,}   dropped {d['out']:>9,}   {why}")

    # Rename check: a former title should carry views BEFORE the article title does.
    con = connect_with_retry(WAREHOUSE, read_only=True)
    redirect_total = defaultdict(int)
    for r in final:
        redirect_total[r["qid"]] += views.get((r["qid"], r["project"], r["redirect"]), 0)
    big = [r for r in final if r["included"] and views.get((r["qid"], r["project"], r["redirect"]), 0)
           >= RENAME_CHECK_SHARE * max(1, redirect_total[r["qid"]])]
    q = """select year(period_start) y, sum(views) from silver.silver_pageviews_monthly
           where project = ? and article = ? group by 1 order by 1"""
    print("\nRename check (yearly views: article title | redirect) for the largest included redirects:")
    for r in big:
        a = dict(con.execute(q, [r["project"], r["target_article"].replace(" ", "_")]).fetchall())
        b = dict(con.execute(q, [r["project"], r["redirect"].replace(" ", "_")]).fetchall())
        print(f"   {r['project']}  {r['redirect']}  ->  {r['target_article'].replace('_', ' ')}")
        for y in sorted(set(a) | set(b)):
            print(f"      {y}  {a.get(y, 0):>10,} | {b.get(y, 0):>10,}")
    con.close()
    print(f"\n{sum(r['included'] for r in final)} of {len(final)} redirects included. Now trigger transform_dag.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
