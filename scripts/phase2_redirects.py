"""Phase 2, step 6a: list redirects (incl. former titles) for every panel article.

    python -m scripts.phase2_redirects

One MediaWiki API request per language edition (up to 50 titles each, with
continuation), 2 s apart. Writes research/corpus/redirect_targets.csv. The
ingestion DAG then fetches pageviews for every included redirect.
"""
from __future__ import annotations

import csv
import json
import sys
import uuid
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")  # Windows: keep non-Latin titles printable
from compliance.decision import enforce  # noqa: E402
from compliance.registry import load_registry  # noqa: E402
from ingestion.common.bronze import safe_key, write_bronze  # noqa: E402
from ingestion.common.http import PoliteClient  # noqa: E402
from research.redirects import parse_redirects, redirect_targets  # noqa: E402

PANEL = ROOT / "research" / "corpus" / "panel_targets.csv"
OUT = ROOT / "research" / "corpus" / "redirect_targets.csv"


def main() -> int:
    reg = load_registry()
    enforce(reg, "wikipedia_rest", "redirects", "ingest")
    panel = list(csv.DictReader(PANEL.open(encoding="utf-8")))
    by_proj: dict[str, list[dict]] = defaultdict(list)
    for t in panel:
        by_proj[t["project"]].append(t)
    client = PoliteClient(min_interval_s=2.0, base_backoff_s=30, max_attempts=5, timeout_s=60)
    run_id = datetime.now(timezone.utc).strftime("redirects_%Y%m%dT%H%M%SZ_") + uuid.uuid4().hex[:6]
    pol = reg.category("wikipedia_rest", "redirects").policy_version
    out, failed = [], []
    for n, (proj, targets) in enumerate(sorted(by_proj.items()), 1):
        titles = [t["article"] for t in targets]
        for i in range(0, len(titles), 50):
            params = {"action": "query", "prop": "redirects", "titles": "|".join(titles[i:i + 50]),
                      "rdnamespace": "0", "rdlimit": "max", "rdprop": "title|fragment",
                      "format": "json", "formatversion": "2", "redirects": "0"}
            page = 0
            while True:
                res = client.get(f"https://{proj}.org/w/api.php", params=params)
                if not res.ok:
                    failed.append(proj)
                    break
                write_bronze(ROOT / "data", "wikipedia_rest", "redirects", safe_key(proj, str(i), str(page)),
                             res.body, res.url[:200], res.status, run_id, pol, extra={"data_category": "redirects"})
                rows, cont = parse_redirects(json.loads(res.body))
                out += redirect_targets(rows, targets, proj)
                if not cont:
                    break
                params = {**params, **cont}
                page += 1
        print(f"  {n}/{len(by_proj)} {proj}: {sum(1 for r in out if r['project'] == proj)} redirects", flush=True)
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["qid", "title", "cell", "project", "target_article", "redirect",
                                           "section_redirect", "included"])
        w.writeheader()
        w.writerows(out)
    inc = [r for r in out if r["included"]]
    print(f"\n{len(out)} redirects found, {len(inc)} included (section redirects excluded: {len(out) - len(inc)})")
    for t, k in Counter(r["title"] for r in inc).most_common():
        print(f"   {k:>4}  {t}")
    if failed:
        print(f"\nFAILED editions ({len(failed)}): {', '.join(sorted(set(failed)))} - rerun to retry")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
