"""Phase 2, step 1: list candidate Wikidata IDs for each corpus concept.

    python -m scripts.phase2_resolve_ids

Writes research/corpus/id_candidates.csv with an empty `chosen` column.
Mark the correct row(s) for each concept with `y`. The selection query uses
ONLY rows marked `y`; nothing is chosen automatically.
"""
from __future__ import annotations

import csv
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")  # Windows: keep non-Latin titles printable
from ingestion.wikidata.connector import WikidataConnector, parse_bindings  # noqa: E402

OUT = ROOT / "research" / "corpus" / "id_candidates.csv"

# what each concept is used for in docs/research/corpus_selection.md
PURPOSE = {
    "television series": "criterion 1: unit type (class; subclasses included)",
    "animated television series": "stratum S4: animated (class)",
    "animated series": "stratum S4: animated (class)",
    "comedy": "criterion 2: genre",
    "television comedy": "criterion 2: genre",
    "sitcom": "criterion 2: genre",
    "sketch comedy": "criterion 2: genre",
    "comedy television series": "criterion 1/2: comedy series class",
    "slapstick": "criterion 2: genre (physical comedy)",
    "Rowan Atkinson": "stratum S1: cast member",
    "United Kingdom": "criterion 5: country of origin",
    # amendment 2
    "no linguistic content": "amendment 2: non-verbal candidate signal (original language)",
    "television series season": "amendment 2: exclude season items",
    "children's television series": "amendment 2: children's audience flag",
    "children's television": "amendment 2: children's audience flag",
    "preschool television": "amendment 2: children's audience flag",
    "children's animated series": "amendment 2: children's audience flag",
    "children's comedy": "amendment 2: children's audience flag",
}
# Concepts added by amendment 2 are chosen by a written rule (--auto), not by hand:
# among exact-label matches, drop items whose type marks them as something else
# (disambiguation page, album, song, person, ship, fictional character, article),
# then take the one with most sitelinks. The choice is printed and marked
# chosen_by=auto_rule so it can be audited or overridden.
AUTO_CONCEPTS = {k for k, v in PURPOSE.items() if v.startswith("amendment 2")}
REJECT_TYPES = ("disambiguation", "album", "song", "single", "human", "ship", "character",
                "article", "family name", "given name", "film", "book", "painting")


def rows_from(payload: bytes) -> list[dict]:
    rows = []
    for b in parse_bindings(payload):
        qid = b["item"].rsplit("/", 1)[-1]
        rows.append({
            "concept": b["label"], "purpose": PURPOSE.get(b["label"], ""), "qid": qid,
            "description": b.get("description", ""), "types": b.get("types", ""),
            "sitelinks": int(b.get("sitelinks", 0)),
            "url": f"https://www.wikidata.org/wiki/{qid}", "chosen": "", "chosen_by": "",
        })
    rows.sort(key=lambda r: (r["concept"], -r["sitelinks"]))
    return rows


def auto_choose(rows: list[dict]) -> list[str]:
    notes = []
    for concept in sorted(AUTO_CONCEPTS):
        cands = [r for r in rows if r["concept"] == concept]
        if any(r["chosen"] == "y" for r in cands):
            continue
        ok = [r for r in cands if not any(t in r["types"].lower() for t in REJECT_TYPES)]
        if ok:
            best = max(ok, key=lambda r: r["sitelinks"])
            best["chosen"], best["chosen_by"] = "y", "auto_rule"
            notes.append(f"{concept}: {best['qid']} ({best['description'][:50]}) of {len(cands)} matches")
        elif cands:
            notes.append(f"{concept}: no candidate passed the type filter ({len(cands)} matches)")
    return notes


def main() -> int:
    auto = "--auto" in sys.argv
    qhash, res = WikidataConnector().run_named("resolve_classes")
    if not res.ok:
        print(f"Wikidata returned HTTP {res.status}; try again in a minute.")
        return 1
    rows = rows_from(res.body)
    if OUT.exists():  # keep earlier human choices
        prev = {r["qid"]: r for r in csv.DictReader(OUT.open(encoding="utf-8"))}
        for r in rows:
            if r["qid"] in prev and prev[r["qid"]].get("chosen", "").lower() == "y":
                r["chosen"] = "y"
                r["chosen_by"] = prev[r["qid"]].get("chosen_by") or "human"
    notes = auto_choose(rows) if auto else []
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()) if rows else ["concept"])
        w.writeheader()
        w.writerows(rows)
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    print(f"query hash {qhash}, retrieved {stamp}, {len(rows)} candidates -> {OUT.relative_to(ROOT)}\n")
    last = None
    for r in rows:
        if r["concept"] != last:
            print(f"== {r['concept']}  ({r['purpose']})")
            last = r["concept"]
        print(f"   {r['qid']:<12} links={r['sitelinks']:<4} {r['description'][:60]:<60} [{r['types'][:50]}]")
    if notes:
        print("\nAUTO-CHOSEN by rule (check these):")
        for n in notes:
            print("   " + n)
    print("\nChosen IDs:", ", ".join(f"{r['concept']}={r['qid']}" for r in rows if r["chosen"] == "y"))
    missing = sorted(set(PURPOSE) - {r['concept'] for r in rows})
    if missing:
        print("\nNo exact-label match for:", ", ".join(missing))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
