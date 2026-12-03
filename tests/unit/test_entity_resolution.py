"""Matcher logic on SYNTHETIC titles; real evaluation uses human-reviewed sheets."""
from entity_resolution.matcher import Candidate, evaluate, match_one, normalise

CANDS = [Candidate("E01", "The Library"), Candidate("E02", "The Return of Mr. Bean"),
         Candidate("E03", "Back to School Mr. Bean"), Candidate("E04", "Tee Off, Mr. Bean", ("tt1",))]


def test_normalise_strips_boilerplate():
    assert normalise("Mr Bean | Back to School | FULL EPISODE (HD)") == "back to school"


def test_exact_id_wins():
    m = match_one("v1", "something else", CANDS, external_ids=("tt1",))
    assert m.entity_id == "E04" and m.method == "exact_id"


def test_fuzzy_and_unresolved_are_not_forced():
    assert match_one("v2", "Mr Bean - Back To School!", CANDS).entity_id == "E03"
    m = match_one("v3", "Bean at the dentist", CANDS)
    assert m.entity_id is None and m.method == "unresolved"


def test_ambiguity_is_flagged_not_accepted():
    cands = [Candidate("A", "Christmas Special"), Candidate("B", "Christmas Special Part 2")]
    m = match_one("v4", "christmas special", cands + [Candidate("C", "Christmas Special")])
    assert m.ambiguous and m.entity_id is None


def test_evaluation_separates_coverage_from_accuracy():
    ms = [match_one("a", "The Library", CANDS), match_one("b", "Return of Mr Bean", CANDS),
          match_one("c", "Bean at the dentist", CANDS), match_one("d", "Back to School", CANDS)]
    gold = {"a": "E01", "b": "E02", "c": None, "d": "E01"}  # d is a deliberate wrong-gold case
    ev = evaluate(ms, gold)
    assert ev.coverage == 0.75          # committed on 3 of 4
    assert ev.precision == round(2 / 3, 4) and ev.recall == round(2 / 3, 4)
    assert ev.false_positives == ["d"] and "c" in ev.unresolved
