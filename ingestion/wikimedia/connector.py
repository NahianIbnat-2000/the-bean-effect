"""Wikimedia connectors: pageviews (Analytics API) and article metadata.

Endpoints
---------
* Pageviews per article:
  https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/
  {project}/{access}/{agent}/{article}/{granularity}/{start}/{end}
* Page summary (canonical title, redirects, Wikidata QID):
  https://{lang}.wikipedia.org/api/rest_v1/page/summary/{title}
* Language links (MediaWiki core REST):
  https://{lang}.wikipedia.org/w/rest.php/v1/page/{title}/links/language

Pageview data are CC0 1.0 (Wikimedia Analytics API access policy).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from typing import Iterable, Optional
from urllib.parse import quote

from ingestion.common.http import FetchResult, PoliteClient

PAGEVIEWS_BASE = "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article"
PAGEVIEWS_FIRST_DAY = date(2015, 7, 1)  # earliest date served; verified in pilot


def article_slug(title: str) -> str:
    """Wikimedia expects underscores for spaces and percent-encoding of the rest."""
    return quote(title.replace(" ", "_"), safe="")


def pageviews_url(project: str, article: str, start: date, end: date,
                  granularity: str = "monthly", access: str = "all-access",
                  agent: str = "user") -> str:
    if granularity not in {"daily", "monthly"}:
        raise ValueError("granularity must be daily or monthly")
    s = max(start, PAGEVIEWS_FIRST_DAY).strftime("%Y%m%d")
    e = end.strftime("%Y%m%d")
    return f"{PAGEVIEWS_BASE}/{project}/{access}/{agent}/{article_slug(article)}/{granularity}/{s}/{e}"


AGGREGATE_BASE = "https://wikimedia.org/api/rest_v1/metrics/pageviews/aggregate"


def aggregate_url(project: str, start: date, end: date, access: str = "all-access", agent: str = "user") -> str:
    """Edition-level monthly total pageviews (the platform baseline)."""
    s = max(start, PAGEVIEWS_FIRST_DAY).strftime("%Y%m%d")
    return f"{AGGREGATE_BASE}/{project}/{access}/{agent}/monthly/{s}/{end.strftime('%Y%m%d')}"


def parse_aggregate(payload: bytes) -> list[dict]:
    """[{project, period_start, access, agent, views}] from an aggregate response."""
    out = []
    for it in json.loads(payload).get("items", []):
        ts = it["timestamp"]
        out.append({"project": it["project"], "period_start": date(int(ts[:4]), int(ts[4:6]), int(ts[6:8])),
                    "access": it["access"], "agent": it["agent"], "granularity": it["granularity"],
                    "views": int(it["views"])})
    return out


def summary_url(lang: str, title: str) -> str:
    return f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{article_slug(title)}"


def langlinks_url(lang: str, title: str) -> str:
    return f"https://{lang}.wikipedia.org/w/rest.php/v1/page/{article_slug(title)}/links/language"


@dataclass(frozen=True)
class PageviewRow:
    project: str
    article: str
    granularity: str
    period_start: date
    access: str
    agent: str
    views: int


def parse_pageviews(payload: bytes) -> list[PageviewRow]:
    """Parse an Analytics API response. Missing periods are simply absent:
    the API omits dates with no recorded views; they are NOT zero-filled here."""
    data = json.loads(payload)
    rows = []
    for it in data.get("items", []):
        ts = it["timestamp"]  # YYYYMMDDHH
        rows.append(PageviewRow(
            project=it["project"], article=it["article"], granularity=it["granularity"],
            period_start=date(int(ts[:4]), int(ts[4:6]), int(ts[6:8])),
            access=it["access"], agent=it["agent"], views=int(it["views"]),
        ))
    return rows


def parse_langlinks(payload: bytes) -> list[dict]:
    """Return [{code, name, key, title}] as served by MediaWiki REST."""
    data = json.loads(payload)
    if not isinstance(data, list):
        raise ValueError("unexpected langlinks payload")
    return [{"code": d["code"], "name": d.get("name"), "key": d["key"], "title": d["title"]} for d in data]


def parse_summary(payload: bytes) -> dict:
    d = json.loads(payload)
    return {
        "title": d.get("title"),
        "canonical": (d.get("titles") or {}).get("canonical"),
        "wikibase_item": d.get("wikibase_item"),
        "pageid": d.get("pageid"),
        "type": d.get("type"),
        "lang": d.get("lang"),
        "description": d.get("description"),
    }


class WikimediaConnector:
    source_id = "wikimedia_pageviews"

    def __init__(self, client: Optional[PoliteClient] = None) -> None:
        self.client = client or PoliteClient(min_interval_s=1.0)

    def fetch_pageviews(self, project: str, article: str, start: date, end: date,
                        granularity: str = "monthly") -> FetchResult:
        return self.client.get(pageviews_url(project, article, start, end, granularity))

    def fetch_summary(self, lang: str, title: str) -> FetchResult:
        return self.client.get(summary_url(lang, title))

    def fetch_langlinks(self, lang: str, title: str) -> FetchResult:
        return self.client.get(langlinks_url(lang, title))

    def project_for(self, lang_code: str) -> str:
        return f"{lang_code}.wikipedia"


def iter_month_starts(start: date, end: date) -> Iterable[date]:
    y, m = start.year, start.month
    while (y, m) <= (end.year, end.month):
        yield date(y, m, 1)
        m += 1
        if m == 13:
            y, m = y + 1, 1
