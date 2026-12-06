"""Former titles from page moves, on SYNTHETIC MediaWiki responses."""
from research.title_moves import classify_moves, move_candidates, norm, parse_revisions, verify_move


def test_parse_and_chain_of_moves_in_any_language():
    payload = {"continue": {"rvcontinue": "1"}, "query": {"pages": [{"title": "C", "revisions": [
        {"timestamp": "2023-05-01T00:00:00Z", "comment": "typo fix"},
        {"timestamp": "2022-03-15T10:00:00Z", "comment": "Anna a déplacé la page [[B]] vers [[C]] : titre"},
        {"timestamp": "2020-01-01T00:00:00Z", "comment": "see [[Foo]] and [[Bar]]"},
        {"timestamp": "2019-06-01T00:00:00Z", "comment": "[[A_x|A x]]を[[B]]へ移動"}]}]}}
    revs, cont = parse_revisions(payload)
    assert cont == {"rvcontinue": "1"} and len(revs) == 4
    c = move_candidates("C", revs)
    assert [(x["old"], x["new"]) for x in c] == [("B", "C"), ("A x", "B")]


def _log(title, target, ns=0, tns=0):
    return {"query": {"logevents": [{"type": "move", "ns": ns, "title": title, "timestamp": "2022-03-15T10:00:01Z",
                                     "params": {"target_ns": tns, "target_title": target}}]}}


def test_verify_requires_a_logged_main_namespace_move():
    cand = {"old": "B", "new": "C", "rev_timestamp": "2022-03-15T10:00:00Z"}
    assert verify_move(cand, _log("B", "C"))["moved_at"] == "2022-03-15T10:00:01Z"
    assert verify_move(cand, _log("B", "Other")) is None
    assert verify_move(cand, _log("B", "C", tns=2)) is None
    assert verify_move(cand, {"query": {"logevents": []}}) is None


def test_classify_against_redirect_review():
    redirects = [{"qid": "Q1", "project": "en.wikipedia", "redirect": "Kept_old", "included": "True"},
                 {"qid": "Q1", "project": "en.wikipedia", "redirect": "Coded out", "included": "False"}]
    moves = [{"qid": "Q1", "project": "en.wikipedia", "old": norm(t)} for t in ("Kept old", "Coded out", "Now a dab")]
    assert [m["status"] for m in classify_moves(moves, redirects)] == [
        "already_included_redirect", "override_excluded_redirect", "date_bounded"]
