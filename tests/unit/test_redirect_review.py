"""Redirect classification on SYNTHETIC inputs (titles only; no real view counts)."""
from research.redirect_review import apply, build_sheet, classify, name_match, normalise, series_names, validate

ENTITY = {"labels": {"en": {"value": "Fawlty Towers"}, "ru": {"value": "Башни Фолти"}},
          "aliases": {"en": [{"value": "Fawlty Towers (TV series)"}]}}


def test_normalise_drops_case_punctuation_accents_and_disambiguator():
    assert normalise("Mr bean") == normalise("Mr. Bean") == "mrbean"
    assert normalise("Башни Фолти (телесериал)") == normalise("Башни Фолти")
    assert normalise("Pokémon_(TV)") == "pokemon"


def test_name_match_exact_near_and_none():
    names = series_names(ENTITY, ["Fawlty_Towers"])
    assert name_match("Fawlty towers", names) == "exact"
    assert name_match("Башни Фолти (телесериал)", names) == "exact"
    assert name_match("Faulty Towers", names) == "near"
    assert name_match("Miss Tibbs & Miss Gatsby", names) == ""


def _r(redirect, qid="Q1", project="en.wikipedia", section=False):
    return {"qid": qid, "title": "Fawlty Towers (1975)", "cell": "V", "project": project,
            "target_article": "Fawlty_Towers", "redirect": redirect, "section_redirect": section,
            "included": not section}


def test_classify_statuses_and_high_impact_override():
    names = {"Q1": series_names(ENTITY, ["Fawlty_Towers"])}
    rs = [_r("Fawlty towers"), _r("Miss Tibbs & Miss Gatsby"), _r("Basil Fawlty quotes"),
          _r("Faulty Towers"), _r("Sybil", section=True)]
    views = {("en.wikipedia", "Fawlty_towers"): 50, ("en.wikipedia", "Miss_Tibbs_&_Miss_Gatsby"): 5000,
             ("en.wikipedia", "Basil_Fawlty_quotes"): 10, ("en.wikipedia", "Faulty_Towers"): 9000}
    c = {r["redirect"]: r["status"] for r in classify(rs, names, views, 1000, {"Q1": 100_000})}
    assert c == {"Fawlty towers": "auto_variant", "Miss Tibbs & Miss Gatsby": "review",
                 "Basil Fawlty quotes": "auto_minor_excluded",
                 "Faulty Towers": "review"}  # name matches, but >= 1% of article views -> human check


def test_sheet_is_blind_and_apply_respects_codes():
    names = {"Q1": series_names(ENTITY, ["Fawlty_Towers"])}
    rs = [_r("Fawlty towers"), _r("Miss Tibbs & Miss Gatsby"), _r("Faulty Towers"), _r("Sybil", section=True)]
    views = {("en.wikipedia", "Miss_Tibbs_&_Miss_Gatsby"): 5000, ("en.wikipedia", "Faulty_Towers"): 9000}
    cl = classify(rs, names, views, 1000, {"Q1": 100_000})
    sheet = build_sheet(cl, seed=7)
    assert len(sheet) == 2 and all("views" not in k for k in sheet[0])
    assert validate(sheet)  # uncoded rows are errors
    for s in sheet:
        s["code"] = "character" if s["redirect"].startswith("Miss") else "same_work"
    assert validate(sheet) == []
    out = {r["redirect"]: (r["redirect_class"], r["included"]) for r in apply(rs, cl, sheet)}
    assert out == {"Fawlty towers": ("name_variant_exact", True), "Miss Tibbs & Miss Gatsby": ("character", False),
                   "Faulty Towers": ("same_work", True), "Sybil": ("section", False)}


def test_short_codes_keep_and_exclude_are_valid():
    rows = [{"item_no": 1, "redirect": "A", "code": "keep"}, {"item_no": 2, "redirect": "B", "code": " Exclude "}]
    assert validate(rows) == []
