"""Smoke-test every Track A source from YOUR machine (acceptance P1-16).

    python -m scripts.check_sources
Prints one line per source: HTTP status and bytes received. Stores nothing.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ingestion.tvmaze.connector import TVmazeConnector, parse_episodes  # noqa: E402
from ingestion.wikidata.connector import WikidataConnector, parse_bindings  # noqa: E402
from ingestion.wikimedia.connector import WikimediaConnector  # noqa: E402
from datetime import date  # noqa: E402

checks = []
r = TVmazeConnector().episodes(1719)
n = len([e for e in parse_episodes(r.body, 1719) if e.type == "regular"]) if r.ok else None
checks.append(("TVmaze episodes (Mr. Bean, show 1719)", r.status, f"regular episodes={n}"))
r = WikidataConnector().entity("Q841367")
checks.append(("Wikidata entity Q841367", r.status, f"bytes={len(r.body or b'')}"))
h, r = WikidataConnector().run_named("resolve_classes")
checks.append(("Wikidata SPARQL resolve_classes", r.status, f"rows={len(parse_bindings(r.body)) if r.ok else None}"))
r = WikimediaConnector().fetch_pageviews("en.wikipedia", "Mr. Bean", date(2026, 10, 1), date(2026, 10, 31))
checks.append(("Wikimedia pageviews", r.status, f"bytes={len(r.body or b'')}"))
for name, status, info in checks:
    print(f"{'OK ' if status == 200 else 'FAIL'} {status}  {name}  {info}")
