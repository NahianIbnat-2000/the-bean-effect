"""TVmaze connector (CC BY-SA; at least 20 calls / 10 s per IP).

Endpoints used: /lookup/shows?imdb=<tt>, /shows/<id>, /shows/<id>/episodes?specials=1
Note: /lookup/shows answers with an HTTP 301 redirect to the show URL on a match
and 404 otherwise; requests follows the redirect, so a 200 means 'found'.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Optional

from ingestion.common.http import FetchResult, PoliteClient

BASE = "https://api.tvmaze.com"


@dataclass(frozen=True)
class Episode:
    tvmaze_id: int
    show_id: int
    season: Optional[int]
    number: Optional[int]
    type: str
    name: str
    airdate: Optional[str]
    runtime: Optional[int]


class TVmazeConnector:
    source_id = "tvmaze"

    def __init__(self, client: Optional[PoliteClient] = None) -> None:
        self.client = client or PoliteClient(min_interval_s=0.6)  # ~16 calls / 10 s, under the stated floor

    def lookup_imdb(self, imdb_id: str) -> FetchResult:
        return self.client.get(f"{BASE}/lookup/shows", params={"imdb": imdb_id})

    def show(self, show_id: int) -> FetchResult:
        return self.client.get(f"{BASE}/shows/{show_id}")

    def episodes(self, show_id: int, specials: bool = True) -> FetchResult:
        return self.client.get(f"{BASE}/shows/{show_id}/episodes", params={"specials": int(specials)})


def parse_episodes(payload: bytes, show_id: int) -> list[Episode]:
    out = []
    for e in json.loads(payload):
        out.append(Episode(tvmaze_id=e["id"], show_id=show_id, season=e.get("season"),
                           number=e.get("number"), type=e.get("type") or "regular",
                           name=e["name"], airdate=e.get("airdate") or None, runtime=e.get("runtime")))
    return out


def parse_show(payload: bytes) -> dict:
    s = json.loads(payload)
    ext = s.get("externals") or {}
    net = s.get("network") or s.get("webChannel") or {}
    return {"tvmaze_id": s["id"], "name": s["name"], "type": s.get("type"), "language": s.get("language"),
            "premiered": s.get("premiered"), "ended": s.get("ended"), "imdb": ext.get("imdb"),
            "thetvdb": ext.get("thetvdb"), "network": net.get("name"),
            "country": ((net.get("country") or {}).get("code"))}
