"""Offline parser tests. Fixtures here are SYNTHETIC and shaped after the
providers' documented response structures; they are not real API data."""
import json

from ingestion.tvmaze.connector import parse_episodes, parse_show
from ingestion.wikidata.connector import parse_bindings, query_hash, wikipedia_sitelinks


def test_tvmaze_parsers():
    eps = json.dumps([
        {"id": 1, "season": 1, "number": 1, "type": "regular", "name": "A", "airdate": "1990-01-01", "runtime": 30},
        {"id": 2, "season": 1, "number": None, "type": "insignificant_special", "name": "S", "airdate": "", "runtime": None},
    ]).encode()
    out = parse_episodes(eps, 99)
    assert [e.type for e in out] == ["regular", "insignificant_special"]
    assert out[1].number is None and out[1].airdate is None
    show = parse_show(json.dumps({"id": 99, "name": "X", "externals": {"imdb": "tt0000001"},
                                  "network": {"name": "N", "country": {"code": "GB"}}}).encode())
    assert show["imdb"] == "tt0000001" and show["country"] == "GB"


def test_wikidata_parsers():
    b = json.dumps({"results": {"bindings": [{"item": {"type": "uri", "value": "http://www.wikidata.org/entity/Q1"}}]}}).encode()
    assert parse_bindings(b) == [{"item": "http://www.wikidata.org/entity/Q1"}]
    ent = json.dumps({"entities": {"Q1": {"sitelinks": {
        "enwiki": {"title": "A"}, "frwiki": {"title": "B"}, "commonswiki": {"title": "C"},
        "enwikiquote": {"title": "D"}, "zh_yuewiki": {"title": "E"}}}}}).encode()
    assert wikipedia_sitelinks(ent, "Q1") == {"en": "A", "fr": "B", "zh-yue": "E"}


def test_query_hash_ignores_whitespace():
    assert query_hash("SELECT  ?x\nWHERE {}") == query_hash("SELECT ?x WHERE {}")
