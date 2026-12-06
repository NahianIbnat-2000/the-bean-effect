"""Redirect parsing on a SYNTHETIC MediaWiki response."""
from research.redirects import parse_redirects, redirect_targets


def test_parse_and_filter_section_redirects():
    payload = {"continue": {"rdcontinue": "123|x"}, "query": {
        "normalized": [{"from": "The_Office_(British_TV_series)", "to": "The Office (British TV series)"}],
        "pages": [{"title": "The Office (British TV series)", "redirects": [
            {"title": "The Office (UK TV series)"},
            {"title": "David Brent", "fragment": "Characters"}]}]}}
    rows, cont = parse_redirects(payload)
    assert cont == {"rdcontinue": "123|x"} and len(rows) == 2
    panel = [{"qid": "Q1", "title": "The Office (2001)", "cell": "V_adult_uk", "project": "en.wikipedia",
              "article": "The Office (British TV series)"}]
    out = redirect_targets(rows + rows, panel, "en.wikipedia")
    assert [(r["redirect"], r["included"]) for r in out] == [("The Office (UK TV series)", True), ("David Brent", False)]


def test_unmatched_pages_are_ignored():
    rows = [{"target": "Something else", "requested_as": "Something else", "redirect": "X", "fragment": ""}]
    assert redirect_targets(rows, [], "en.wikipedia") == []
