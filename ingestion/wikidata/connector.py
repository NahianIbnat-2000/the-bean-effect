"""Wikidata connector (CC0). SPARQL via WDQS with a 60 s server limit.

Queries are stored as files under ingestion/wikidata/queries/ and hashed, so a
selection run can be reproduced and logged (corpus selection protocol).
The endpoint URL is configurable because WDQS is migrating backends in 2026-27.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Optional

from ingestion.common.http import FetchResult, PoliteClient

DEFAULT_ENDPOINT = "https://query.wikidata.org/sparql"
QUERY_DIR = Path(__file__).parent / "queries"


def query_hash(sparql: str) -> str:
    return hashlib.sha256(" ".join(sparql.split()).encode()).hexdigest()[:16]


class WikidataConnector:
    source_id = "wikidata"

    def __init__(self, client: Optional[PoliteClient] = None, endpoint: str = DEFAULT_ENDPOINT) -> None:
        self.client = client or PoliteClient(min_interval_s=2.0)
        self.endpoint = endpoint

    def sparql(self, query: str, timeout_s: int = 55) -> FetchResult:
        return self.client.get(self.endpoint, params={"query": query, "format": "json", "timeout": timeout_s * 1000})

    def entity(self, qid: str) -> FetchResult:
        return self.client.get(f"https://www.wikidata.org/wiki/Special:EntityData/{qid}.json")

    def run_named(self, name: str, **params: str) -> tuple[str, FetchResult]:
        q = (QUERY_DIR / f"{name}.rq").read_text()
        for k, v in params.items():
            q = q.replace("{{" + k + "}}", v)
        return query_hash(q), self.sparql(q)


def parse_bindings(payload: bytes) -> list[dict]:
    data = json.loads(payload)
    return [{k: v.get("value") for k, v in row.items()} for row in data["results"]["bindings"]]


def wikipedia_sitelinks(entity_payload: bytes, qid: str) -> dict[str, str]:
    """{lang_code: title} for Wikipedia editions only (keys like 'frwiki')."""
    ent = json.loads(entity_payload)["entities"][qid]
    out = {}
    for site, link in (ent.get("sitelinks") or {}).items():
        if site.endswith("wiki") and site not in {"commonswiki", "specieswiki", "metawiki",
                                                   "mediawikiwiki", "wikidatawiki", "sourceswiki"}:
            out[site[:-4].replace("_", "-")] = link["title"]
    return out
