"""Phase 2, step 4b: check the codes and build the corpus.

    python -m scripts.phase2_apply_coding

Reads data/review/coding_sheet.csv, reports any invalid or missing codes
(nothing is written until the sheet is clean), then writes
research/corpus/coding_results.csv (codes, evidence URL and short quote only,
no Wikipedia text) and research/corpus/corpus_v1.csv (the corpus).
"""
from __future__ import annotations

import csv
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")  # Windows: keep non-Latin titles printable
from research.coding import assign, validate  # noqa: E402

SHEET = ROOT / "data" / "review" / "coding_sheet.csv"
LOG = ROOT / "research" / "corpus" / "selection_log.csv"
OUT = ROOT / "research" / "corpus"


def main() -> int:
    rows = list(csv.DictReader(SHEET.open(encoding="utf-8-sig")))
    errs = validate(rows)
    if errs:
        print(f"{len(errs)} problems; fix them in the sheet and rerun:")
        for e in errs:
            print(f"  item {e.item_no} {e.title[:40]}: {e.problem}")
        return 1
    log = {r["qid"]: r for r in csv.DictReader(LOG.open(encoding="utf-8"))}
    res = assign(rows, log)
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for r in res:
        r["coded_by"], r["applied_at"] = "Nahian Ibnat (single coder)", stamp
    for name, data in (("coding_results.csv", res), ("corpus_v1.csv", [r for r in res if r["in_corpus"]])):
        with (OUT / name).open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(res[0].keys()))
            w.writeheader()
            w.writerows(data)
    print("Codes:", dict(Counter((r["dialogue_code"] or "excluded", r["audience_code"] or "-") for r in res)))
    print("\nCORPUS v1")
    for cell in ("S1_atkinson", "NV_adult", "NV_children", "V_adult_uk", "V_children_uk"):
        members = sorted((r for r in res if r["cell"] == cell and r["in_corpus"]),
                         key=lambda r: -r["wikipedia_editions"])
        print(f"  {cell}: {len(members)}")
        for r in members:
            print(f"     {r['wikipedia_editions']:>3} eds  {r['title']}")
    print("\nNot in corpus:", Counter(r["reason"].split(";")[0] for r in res if not r["in_corpus"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
