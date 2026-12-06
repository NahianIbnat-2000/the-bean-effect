"""Coding workflow on SYNTHETIC rows."""
from research.coding import assign, build_sheet, cell_for, validate

SHORT = [{"qid": f"Q{i}", "label": f"Show {i}", "en_title": f"Show {i}", "first_broadcast": "1995-01-01",
          "stratum": "NV_adult", "nonverbal_signal": "slapstick", "wikipedia_editions": "40"} for i in range(1, 6)]


def test_sheet_is_blind_shuffled_and_deduplicated():
    sheet = build_sheet(SHORT + [SHORT[0]], {}, seed=7)
    assert len(sheet) == 5 and sheet[0]["title"].endswith("(1995)")
    for col in ("stratum", "nonverbal_signal", "wikipedia_editions"):
        assert all(col not in r for r in sheet)
    assert [r["qid"] for r in sheet] == [r["qid"] for r in build_sheet(SHORT, {}, seed=7)]
    assert [r["qid"] for r in sheet] != [r["qid"] for r in SHORT]


def test_validation():
    ok = {"item_no": 1, "title": "A", "dialogue_code": "nonverbal", "audience_code": "children", "evidence_quote": "no dialogue"}
    assert validate([ok]) == []
    assert validate([{**ok, "dialogue_code": "silent"}])
    assert validate([{**ok, "evidence_quote": ""}])
    assert validate([{**ok, "evidence_quote": "word " * 30}])
    assert validate([{"item_no": 2, "title": "B", "exclude_reason": "not a comedy"}]) == []
    assert validate([{**ok, "dialogue_code": "unsure", "evidence_quote": ""}]) == []


def test_cells():
    assert cell_for("verbal", "adult_general", True, True)[0] == "S1_atkinson"
    assert cell_for("nonverbal", "children", False, False)[0] == "NV_children"
    assert cell_for("verbal", "adult_general", True, False)[0] == "V_adult_uk"
    assert cell_for("verbal", "children", False, False)[0] is None
    assert cell_for("mixed", "children", True, False)[0] is None


def test_assign_caps_cells_at_ten_by_editions():
    coded = [{"qid": f"Q{i}", "title": f"S{i}", "dialogue_code": "nonverbal", "audience_code": "children",
              "evidence_quote": "x", "wikipedia_url": "u"} for i in range(12)]
    log = {f"Q{i}": {"uk_origin": "False", "atkinson": "False", "wikipedia_editions": str(100 - i)} for i in range(12)}
    res = assign(coded, log)
    kept = [r["qid"] for r in res if r["in_corpus"]]
    assert len(kept) == 10 and "Q10" not in kept and "Q0" in kept
    assert all("cell full" in r["reason"] for r in res if not r["in_corpus"])
