"""Phase 2, step 2: run corpus selection against live Wikidata.

    python -m scripts.phase2_select_corpus

1. Seed check: the 18 seed titles are evaluated against every rule, so we see
   which rules drop which known shows before trusting the shortlist.
2. Pool: comedy TV series passing the query-level filters.
3. Attributes: Wikipedia-only edition counts, animated flag, Atkinson in cast.
4. Writes research/corpus/{seed_check,selection_log,coding_shortlist}.csv and
   stores every raw SPARQL response in Bronze (wikidata/query_results).
Nothing here is a final corpus: S2 and S3 need human dialogue coding.
"""
from __future__ import annotations

import csv
import sys
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")  # Windows: keep non-Latin titles printable

from compliance.decision import enforce  # noqa: E402
from compliance.registry import load_registry  # noqa: E402
from ingestion.common.bronze import write_bronze  # noqa: E402
from ingestion.common.http import PoliteClient  # noqa: E402
from ingestion.wikidata.connector import QUERY_DIR, WikidataConnector, parse_bindings, query_hash  # noqa: E402
from research.corpus_selection import (  # noqa: E402
    SLAPSTICK_IDS, ChosenIds, Entity, entities_from_pool, flag_outliers, log_rows, mark_parts,
    merge_attributes, parse_date, qid, stratify,
)

OUT = ROOT / "research" / "corpus"
DATA = ROOT / "data"
BATCH = 80


def _write(path: Path, rows: list[dict]) -> None:
    if not rows:
        path.write_text("")
        return
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main() -> int:
    reg = load_registry()
    enforce(reg, "wikidata", "query_results", "ingest")
    enforce(reg, "wikidata", "query_results", "retain")
    ids = ChosenIds.from_csv(OUT / "id_candidates.csv")
    run_id = datetime.now(timezone.utc).strftime("corpus_%Y%m%dT%H%M%SZ_") + uuid.uuid4().hex[:6]
    retrieved = datetime.now(timezone.utc).isoformat(timespec="seconds")
    wd = WikidataConnector(PoliteClient(min_interval_s=3.0, base_backoff_s=30, max_attempts=4, timeout_s=70))
    pol = reg.category("wikidata", "query_results")
    hashes = {}

    def run(name: str, **params) -> list[dict]:
        q = (QUERY_DIR / f"{name}.rq").read_text()
        for k, v in params.items():
            q = q.replace("{{" + k + "}}", v)
        h = query_hash(q)
        res = wd.sparql(q)
        if not res.ok:
            raise SystemExit(f"{name}: HTTP {res.status}. If 429/500/504, wait a minute and rerun.")
        write_bronze(DATA, "wikidata", "query_results", f"{name}__{h}", res.body, res.url[:200],
                     res.status, run_id, pol.policy_version, extra={"data_category": "query_results", "query_hash": h})
        hashes.setdefault(name, []).append(h)
        return parse_bindings(res.body)

    wd_list = lambda xs: " ".join(f"wd:{x}" for x in xs)  # noqa: E731
    missing = [n for n, v in (("no linguistic content", ids.no_language), ("children's genres", ids.children),
                              ("television series season", ids.season_class)) if not v]
    if missing:
        print("WARNING: no chosen ID for", ", ".join(missing), "- run: python -m scripts.phase2_resolve_ids --auto")
    attr = lambda items: run("item_attributes", ITEMS=wd_list(items), ANIMATED=", ".join(f"wd:{a}" for a in ids.animated),  # noqa: E731
                             ATKINSON=ids.atkinson, TV_CLASS=ids.tv_class, SEASON_CLASS=ids.season_class or "Q0")

    # 1. seed lookup (titles -> items)
    seed = yaml.safe_load((ROOT / "configs" / "corpus_seed.yaml").read_text())["candidates"]
    canonical = {"Mr. Bean (animated TV series)": "Mr. Bean: The Animated Series"}
    titles = [canonical.get(c["en_title"], c["en_title"]) for c in seed]
    label_by_title = {canonical.get(c["en_title"], c["en_title"]): c["dialogue"] for c in seed}
    esc = lambda t: t.replace("\\", "\\\\").replace('"', '\\"')  # noqa: E731
    sb = run("seed_lookup", TITLES=" ".join(f'"{esc(t)}"@en' for t in titles))

    # 2. pool + attributes
    pool = entities_from_pool(run("corpus_pool", GENRES=wd_list(ids.genres), TV_CLASS=ids.tv_class))
    keys = list(pool)
    for i in range(0, len(keys), BATCH):
        merge_attributes(pool, attr(keys[i:i + BATCH]))

    # seeds: use the pool entity when the seed is in the pool, else evaluate separately
    seeds: dict[str, Entity] = {}
    outside: dict[str, Entity] = {}
    for b in sb:
        q = qid(b["item"])
        lab = label_by_title.get(b["enTitle"])
        if q in pool:
            pool[q].seed_label = lab
            seeds[q] = pool[q]
        else:
            outside[q] = Entity(q, b.get("itemLabel", q), b["enTitle"], parse_date(b.get("start")),
                                set(filter(None, b.get("origins", "").split("|"))), set(), seed_label=lab)
    if outside:
        merge_attributes(outside, attr(list(outside)))
    seeds.update(outside)

    mark_parts({**pool, **outside})
    for e in list(pool.values()) + list(outside.values()):
        e.evaluate(ids)
    ents = list(pool.values())
    flag_outliers(ents)
    strata = stratify(ents)

    found = {e.en_title for e in seeds.values()}
    seed_rows = [{"seed_title": e.en_title, "qid": e.qid, "provisional_label": e.seed_label,
                  "first_broadcast": e.start.isoformat() if e.start else "", "wikipedia_editions": e.wp_links,
                  "animated": e.animated, "children": e.children, "uk_origin": e.uk,
                  "nonverbal_signal": e.nonverbal_signal, **e.checks, "eligible": e.eligible,
                  "fail_reasons": e.fail_reasons} for e in seeds.values()]
    seed_rows += [{"seed_title": t, "qid": "", "provisional_label": label_by_title[t], "eligible": False,
                   "fail_reasons": "English title not found in Wikidata"} for t in titles if t not in found]
    _write(OUT / "seed_check.csv", seed_rows)

    # amendment-2 effect: old S3 rule (slapstick or animated) vs new signals
    elig = [e for e in ents if e.eligible]
    old_s3 = [e for e in elig if not e.atkinson and (e.genres & SLAPSTICK_IDS or e.animated)]
    effects = {
        "eligible_before_season_rule": sum(1 for e in ents if all(v for k, v in e.checks.items() if k != "c6_not_season_or_part")),
        "eligible_after_season_rule": len(elig),
        "excluded_as_season_or_part": sum(1 for e in ents if not e.checks["c6_not_season_or_part"]),
        "old_S3_pool_slapstick_or_animated": len(old_s3),
        "new_nonverbal_pool": sum(1 for e in elig if e.nonverbal_signal and not e.atkinson),
        "signal_no_linguistic_content": sum(1 for e in elig if "no_linguistic_content" in e.nonverbal_signal),
        "signal_slapstick": sum(1 for e in elig if "slapstick" in e.nonverbal_signal),
        "children_flag": sum(e.children for e in elig),
        "flagged_for_edition_review": sum(1 for e in elig if e.review_flags),
    }
    (OUT / "amendment2_effects.json").write_text(__import__("json").dumps(effects, indent=2))

    # 4. outputs
    _write(OUT / "selection_log.csv", log_rows(ents, strata, ";".join(sum(hashes.values(), [])), retrieved))
    short = [{"stratum": s, "rank": i + 1, "qid": e.qid, "label": e.name, "en_title": e.en_title,
              "wikipedia_editions": e.wp_links, "first_broadcast": e.start.isoformat() if e.start else "",
              "uk_origin": e.uk, "animated": e.animated, "children": e.children,
              "nonverbal_signal": e.nonverbal_signal, "review_flags": "; ".join(e.review_flags),
              "coder1_code": "", "coder1_evidence_url": "", "coder1_evidence_quote": "",
              "coder2_code": "", "coder2_evidence_url": "", "coder2_evidence_quote": "", "resolved_code": ""}
             for s, xs in strata.items() for i, e in enumerate(xs)]
    _write(OUT / "coding_shortlist.csv", short)

    # summary
    fails = Counter(r for e in ents for r in e.fail_reasons.split("; ") if r)
    fails = Counter({(k if not k.startswith("part of") else "part of another pool item"): v for k, v in fails.items()})
    print(f"run {run_id}  retrieved {retrieved}\n")
    print("SEED CHECK (18 seed titles)")
    for r in seed_rows:
        extra = f"  [{r.get('nonverbal_signal')}]" if r.get("nonverbal_signal") else ""
        kids = " children" if r.get("children") else ""
        print(f"  {'PASS' if r['eligible'] else 'FAIL'}  {r['seed_title'][:38]:<38}{kids}{extra} {r.get('fail_reasons','')}")
    print(f"\nPOOL: {len(ents)} comedy TV series; {len(elig)} eligible")
    print("  failure reasons:", dict(fails.most_common(6)))
    print("  amendment 2 effects:", effects)
    for s_, xs in strata.items():
        print(f"\n{s_}: {len(xs)}")
        for e in xs[:15]:
            flag = "  [check editions]" if e.review_flags else ""
            print(f"   {e.wp_links:>3} eds  {e.name[:42]:<42} {e.nonverbal_signal}{flag}")
    print("\nFiles: research/corpus/seed_check.csv, selection_log.csv, coding_shortlist.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
