"""Phase 2, step 5a: build the pageview target list for the corpus.

    python -m scripts.phase2_panel_targets

Reads research/corpus/corpus_v1.csv, fetches every series' Wikipedia sitelinks
from the Wikidata entity API (wbgetentities, up to 50 items per request), and
writes research/corpus/panel_targets.csv (one row per series and edition).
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
from ingestion.common.bronze import write_bronze  # noqa: E402
from ingestion.common.http import PoliteClient  # noqa: E402
from research.panel_targets import targets_from_entities  # noqa: E402

CORPUS = ROOT / "research" / "corpus" / "corpus_v1.csv"
OUT = ROOT / "research" / "corpus" / "panel_targets.csv"
API = "https://www.wikidata.org/w/api.php"


def main() -> int:
    reg = load_registry()
    enforce(reg, "wikidata", "entities", "ingest")
    corpus = {r["qid"]: r for r in csv.DictReader(CORPUS.open(encoding="utf-8"))}
    client = PoliteClient(min_interval_s=2.0, base_backoff_s=20, max_attempts=4, timeout_s=60)
    run_id = datetime.now(timezone.utc).strftime("panel_%Y%m%dT%H%M%SZ_") + uuid.uuid4().hex[:6]
    ids, merged = list(corpus), {"entities": {}}
    for i in range(0, len(ids), 50):
        batch = ids[i:i + 50]
        res = client.get(API, params={"action": "wbgetentities", "ids": "|".join(batch),
                                      "props": "sitelinks/urls", "format": "json"})
        if not res.ok:
            last = res.records[-1] if res.records else None
            print(f"Wikidata entity API failed: HTTP {res.status}, error {last.error if last else 'unknown'}")
            return 1
        write_bronze(ROOT / "data", "wikidata", "entities", f"sitelinks__{i}", res.body, res.url[:200],
                     res.status, run_id, reg.category("wikidata", "entities").policy_version,
                     extra={"data_category": "entities"})
        merged["entities"].update(json.loads(res.body).get("entities", {}))
    rows = targets_from_entities(merged, corpus)
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["qid", "title", "cell", "project", "lang", "article"])
        w.writeheader()
        w.writerows(rows)
    per = Counter(r["title"] for r in rows)
    print(f"{len(rows)} targets for {len(per)} series -> {OUT.relative_to(ROOT)}")
    for t, n in per.most_common():
        print(f"   {n:>3} editions  {t}")
    missing = set(r["title"] for r in corpus.values()) - set(per)
    if missing:
        print("No Wikipedia sitelinks returned for:", ", ".join(sorted(missing)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
