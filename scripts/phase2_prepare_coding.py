"""Phase 2, step 4a: build the blind coding sheet.

    python -m scripts.phase2_prepare_coding

Fetches the English Wikipedia summary for every shortlisted series (polite,
2 s apart), stores raw responses in Bronze, and writes
data/review/coding_sheet.csv (git-ignored: it contains Wikipedia text).
Open it in Excel, fill dialogue_code, audience_code and evidence_quote, save as CSV.
"""
from __future__ import annotations

import csv
import json
import secrets
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")  # Windows: keep non-Latin titles printable
from compliance.decision import enforce  # noqa: E402
from compliance.registry import load_registry  # noqa: E402
from ingestion.common.bronze import safe_key, write_bronze  # noqa: E402
from ingestion.common.http import PoliteClient  # noqa: E402
from ingestion.wikimedia.connector import WikimediaConnector  # noqa: E402
from research.coding import SHEET_COLUMNS, build_sheet  # noqa: E402

SHORTLIST = ROOT / "research" / "corpus" / "coding_shortlist.csv"
SHEET = ROOT / "data" / "review" / "coding_sheet.csv"
META = ROOT / "research" / "corpus" / "coding_sheet_meta.json"


def main() -> int:
    if SHEET.exists() and "--force" not in sys.argv:
        print(f"{SHEET.relative_to(ROOT)} already exists; not overwriting your codes. Use --force to rebuild.")
        return 1
    reg = load_registry()
    enforce(reg, "wikipedia_rest", "summary", "ingest")
    shortlist = list(csv.DictReader(SHORTLIST.open(encoding="utf-8")))
    run_id = datetime.now(timezone.utc).strftime("coding_%Y%m%dT%H%M%SZ_") + uuid.uuid4().hex[:6]
    conn = WikimediaConnector(PoliteClient(min_interval_s=2.0, base_backoff_s=30, max_attempts=5))
    summaries, failed = {}, []
    uniq = {r["qid"]: r for r in shortlist}
    for i, (q, r) in enumerate(uniq.items(), 1):
        res = conn.fetch_summary("en", r["en_title"])
        if res.ok:
            write_bronze(ROOT / "data", "wikipedia_rest", "summary", safe_key("en", r["en_title"]), res.body,
                         res.url, res.status, run_id, reg.category("wikipedia_rest", "summary").policy_version,
                         extra={"data_category": "summary"})
            d = json.loads(res.body)
            summaries[q] = {"extract": d.get("extract", ""),
                            "url": ((d.get("content_urls") or {}).get("desktop") or {}).get("page")}
        else:
            failed.append(r["en_title"])
        print(f"  {i}/{len(uniq)} {r['en_title'][:50]}: {res.status}", flush=True)
    seed = secrets.randbelow(10**9)
    rows = build_sheet(shortlist, summaries, seed)
    SHEET.parent.mkdir(parents=True, exist_ok=True)
    with SHEET.open("w", newline="", encoding="utf-8-sig") as fh:  # utf-8-sig so Excel shows accents
        w = csv.DictWriter(fh, fieldnames=SHEET_COLUMNS)
        w.writeheader()
        w.writerows(rows)
    META.write_text(json.dumps({"run_id": run_id, "shuffle_seed": seed, "items": len(rows),
                                "summaries_missing": failed, "coder": "single coder (Nahian Ibnat)",
                                "blind": "no cell, flags or edition counts shown"}, indent=2))
    print(f"\n{len(rows)} items -> {SHEET.relative_to(ROOT)} (shuffle seed {seed}); "
          f"{len(failed)} summaries missing")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
