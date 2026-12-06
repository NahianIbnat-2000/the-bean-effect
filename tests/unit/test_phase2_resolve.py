"""Parser for the ID-candidate list, on a SYNTHETIC SPARQL response."""
import json

from scripts.phase2_resolve_ids import rows_from


def test_rows_sorted_by_concept_then_sitelinks_and_nothing_chosen():
    payload = json.dumps({"results": {"bindings": [
        {"label": {"value": "comedy"}, "item": {"value": "http://www.wikidata.org/entity/Q2"},
         "sitelinks": {"value": "5"}, "description": {"value": "b"}},
        {"label": {"value": "comedy"}, "item": {"value": "http://www.wikidata.org/entity/Q1"},
         "sitelinks": {"value": "90"}, "types": {"value": "genre"}},
        {"label": {"value": "United Kingdom"}, "item": {"value": "http://www.wikidata.org/entity/Q9"},
         "sitelinks": {"value": "300"}},
    ]}}).encode()
    rows = rows_from(payload)
    assert [r["qid"] for r in rows] == ["Q9", "Q1", "Q2"]
    assert all(r["chosen"] == "" for r in rows)
    assert rows[1]["purpose"].startswith("criterion 2")


def test_auto_choose_skips_wrong_types_and_keeps_human_choices():
    from scripts.phase2_resolve_ids import auto_choose
    rows = [
        {"concept": "no linguistic content", "qid": "Q1", "types": "Wikimedia disambiguation page", "sitelinks": 50, "description": "", "chosen": "", "chosen_by": ""},
        {"concept": "no linguistic content", "qid": "Q2", "types": "language", "sitelinks": 10, "description": "d", "chosen": "", "chosen_by": ""},
        {"concept": "children's television series", "qid": "Q3", "types": "television genre", "sitelinks": 5, "description": "", "chosen": "y", "chosen_by": "human"},
        {"concept": "children's television series", "qid": "Q4", "types": "television genre", "sitelinks": 99, "description": "", "chosen": "", "chosen_by": ""},
    ]
    notes = auto_choose(rows)
    chosen = {r["qid"]: r["chosen_by"] for r in rows if r["chosen"] == "y"}
    assert chosen == {"Q2": "auto_rule", "Q3": "human"}
    assert any("Q2" in n for n in notes)
