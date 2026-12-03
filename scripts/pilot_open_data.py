"""Phase 1 pilot: real Wikimedia responses for the provisional seed corpus.

Usage (Git Bash on Windows or Linux):
    python -m scripts.pilot_open_data --interval 20 --out data

Writes raw payloads to Bronze with provenance sidecars and appends one JSON line
per HTTP attempt to data/pilot/audit_<run_id>.jsonl. Safe to re-run: Bronze
writes are idempotent, and with --skip-existing any key already present in
Bronze (any date) is not requested again.
"""
from __future__ import annotations

import argparse
import json
import sys
import uuid
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ingestion.common.bronze import safe_key, write_bronze  # noqa: E402
from ingestion.common.http import PoliteClient  # noqa: E402
from ingestion.wikimedia.connector import (  # noqa: E402
    WikimediaConnector, parse_langlinks, parse_summary,
)
from compliance.registry import load_registry  # noqa: E402
from compliance.decision import enforce  # noqa: E402

SEED_FILE = ROOT / "configs" / "corpus_seed.yaml"
PV_START = date(2015, 7, 1)
PV_END = date(2026, 11, 30)
LANGLINK_ENTITIES = ["Mr. Bean", "Blackadder", "Shaun the Sheep"]


def load_seed() -> list[dict]:
    import yaml
    return yaml.safe_load(SEED_FILE.read_text())["candidates"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--interval", type=float, default=20.0)
    ap.add_argument("--out", type=Path, default=ROOT / "data")
    ap.add_argument("--max-langs", type=int, default=400)
    ap.add_argument("--skip-existing", action="store_true")
    args = ap.parse_args()

    registry = load_registry()
    pv_policy = registry.policy("wikimedia_pageviews")
    run_id = datetime.now(timezone.utc).strftime("pilot_%Y%m%dT%H%M%SZ_") + uuid.uuid4().hex[:6]
    audit = args.out / "pilot" / f"audit_{run_id}.jsonl"
    audit.parent.mkdir(parents=True, exist_ok=True)

    conn = WikimediaConnector(PoliteClient(min_interval_s=args.interval, base_backoff_s=60, max_attempts=6))

    def exists(key: str) -> bool:
        return args.skip_existing and any((args.out / "bronze").rglob(f"{key}.json"))

    def log(kind: str, key: str, res) -> None:
        with audit.open("a") as fh:
            for r in res.records:
                fh.write(json.dumps({"run_id": run_id, "kind": kind, "key": key, **r.to_dict()}) + "\n")

    def store(dataset: str, key: str, res) -> None:
        if res.ok:
            write_bronze(args.out, "wikimedia_pageviews" if dataset == "pageviews" else "wikipedia_rest",
                         dataset, key, res.body, res.url, res.status, run_id,
                         policy_version=pv_policy.policy_version)

    for sid, cat in [("wikimedia_pageviews", "pageviews"), ("wikipedia_rest", "summary"), ("wikipedia_rest", "langlinks")]:
        enforce(registry, sid, cat, "ingest")
        enforce(registry, sid, cat, "retain")
    seed = load_seed()
    # 1. summaries (canonical title, redirect resolution, QID)
    for c in seed:
        key = safe_key("en", c["en_title"])
        if exists(key):
            continue
        res = conn.fetch_summary("en", c["en_title"])
        log("summary", key, res); store("summary", key, res)
        print(f"summary {c['en_title']!r}: {res.status}", flush=True)

    # 2. English monthly pageviews for every candidate
    for c in seed:
        key = safe_key("en.wikipedia", c["en_title"], "monthly")
        if exists(key):
            continue
        res = conn.fetch_pageviews("en.wikipedia", c["en_title"], PV_START, PV_END, "monthly")
        log("pageviews", key, res); store("pageviews", key, res)
        print(f"pageviews en {c['en_title']!r}: {res.status}", flush=True)

    # 3. coverage check at daily grain (does the series start on 2015-07-01?)
    key = safe_key("en.wikipedia", "Mr. Bean", "daily_2015H2")
    res = conn.fetch_pageviews("en.wikipedia", "Mr. Bean", date(2015, 6, 1), date(2015, 12, 31), "daily")
    log("pageviews_daily", key, res); store("pageviews", key, res)
    print(f"daily coverage check: {res.status}", flush=True)

    # 4. language links for three anchor entities, then per-language pageviews for Mr. Bean
    links_by_entity: dict[str, list[dict]] = {}
    for title in LANGLINK_ENTITIES:
        key = safe_key("en", title, "langlinks")
        hit = list((args.out / "bronze").rglob(f"{key}.json")) if args.skip_existing else []
        if hit:
            links_by_entity[title] = parse_langlinks(hit[0].read_bytes())
            continue
        res = conn.fetch_langlinks("en", title)
        log("langlinks", key, res); store("langlinks", key, res)
        print(f"langlinks {title!r}: {res.status}", flush=True)
        if res.ok:
            links_by_entity[title] = parse_langlinks(res.body)

    for title, links in links_by_entity.items():
        for ln in links[: args.max_langs]:
            proj = f"{ln['code']}.wikipedia"
            key = safe_key(proj, ln["title"], "monthly")
            if exists(key):
                continue
            res = conn.fetch_pageviews(proj, ln["title"], PV_START, PV_END, "monthly")
            log("pageviews", key, res); store("pageviews", key, res)
            print(f"pageviews {proj} {ln['title']!r} ({title}): {res.status}", flush=True)
    print("done", run_id, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
