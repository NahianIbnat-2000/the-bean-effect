"""Phase 2, step 6d: find former titles from page moves and verify them in the move log.

    python -m scripts.phase2_title_moves

For every panel article: its revisions since 2015-07 (edit summaries only, no
text; 500 per request), then one move-log request per candidate former title.
Requests are 1.5 s apart. Writes research/corpus/title_moves.csv. The next
ingestion run fetches pageviews for date-bounded former titles.
"""
from __future__ import annotations

import csv
import json
import sys
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")  # Windows: keep non-Latin titles printable
from compliance.decision import enforce  # noqa: E402
from compliance.registry import load_registry  # noqa: E402
from ingestion.common.bronze import safe_key, write_bronze  # noqa: E402
from ingestion.common.http import PoliteClient  # noqa: E402
from research.title_moves import classify_moves, move_candidates, norm, parse_revisions, verify_move  # noqa: E402

CORPUS = ROOT / "research" / "corpus"
PANEL = CORPUS / "panel_targets.csv"
REDIRECTS = CORPUS / "redirect_targets.csv"
OUT = CORPUS / "title_moves.csv"
SINCE = "2015-07-01T00:00:00Z"
COLS = ["qid", "title", "cell", "project", "target_article", "old", "new", "moved_at", "rev_timestamp", "status"]


def main() -> int:
    reg = load_registry()
    enforce(reg, "wikipedia_rest", "redirects", "ingest")  # same source and terms: MediaWiki API metadata
    pol = reg.category("wikipedia_rest", "redirects").policy_version
    panel = list(csv.DictReader(PANEL.open(encoding="utf-8")))
    redirects = list(csv.DictReader(REDIRECTS.open(encoding="utf-8")))
    client = PoliteClient(min_interval_s=1.5, base_backoff_s=30, max_attempts=5, timeout_s=60)
    run_id = datetime.now(timezone.utc).strftime("moves_%Y%m%dT%H%M%SZ_") + uuid.uuid4().hex[:6]
    moves, failed, n_req = [], [], 0

    def get(proj, params, key):
        nonlocal n_req
        n_req += 1
        res = client.get(f"https://{proj}.org/w/api.php", params={**params, "format": "json", "formatversion": "2"})
        if not res.ok:
            return None
        write_bronze(ROOT / "data", "wikipedia_rest", "redirects", key, res.body, res.url[:200], res.status,
                     run_id, pol, extra={"data_category": "page_moves"})
        return json.loads(res.body)

    for i, t in enumerate(panel, 1):
        proj, art = t["project"], t["article"]
        params = {"action": "query", "prop": "revisions", "titles": art, "rvprop": "timestamp|comment",
                  "rvlimit": "max", "rvend": SINCE}
        revs, page, ok = [], 0, True
        while True:
            body = get(proj, params, safe_key("revs", proj, art, str(page)))
            if body is None:
                ok = False
                break
            r, cont = parse_revisions(body)
            revs += r
            if not cont:
                break
            params = {**params, **cont}
            page += 1
        if not ok:
            failed.append(f"{proj}:{art}")
            continue
        for c in move_candidates(art, revs):
            log = get(proj, {"action": "query", "list": "logevents", "letype": "move", "letitle": c["old"],
                             "leprop": "title|timestamp|details|type", "lelimit": "50"},
                      safe_key("movelog", proj, c["old"]))
            if log is None:
                failed.append(f"{proj}:{c['old']} (log)")
                continue
            v = verify_move(c, log)
            if v:
                moves.append({**v, "qid": t["qid"], "title": t["title"], "cell": t["cell"], "project": proj,
                              "target_article": norm(art)})
        if i % 25 == 0:
            print(f"  {i}/{len(panel)} articles, {n_req} requests, {len(moves)} verified moves", flush=True)

    rows = classify_moves(moves, redirects)
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"\n{len(rows)} verified moves since 2015-07 ({n_req} requests) -> {OUT.relative_to(ROOT)}")
    for s, k in Counter(r["status"] for r in rows).most_common():
        print(f"   {k:>4}  {s}")
    for r in rows:
        if r["status"] != "already_included_redirect":
            print(f"   {r['status']:<27} {r['project']:<14} {r['old']}  ->  {r['new']}  ({r['moved_at'][:10]})")
    if failed:
        print(f"\nFAILED ({len(failed)}): {', '.join(failed[:20])} - rerun to retry")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
