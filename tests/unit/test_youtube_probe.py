"""Track B probe logic on SYNTHETIC responses. No real YouTube data."""
from ingestion.youtube.probe import classify_availability


def test_classification_does_not_equate_disabled_with_mfk():
    assert classify_availability("a", {"statistics": {"commentCount": "0"}, "status": {"madeForKids": True}}, 200)["comment_status"] == "available"
    assert classify_availability("b", {"statistics": {}, "status": {"madeForKids": True}}, 200)["comment_status"] == "disabled_mfk"
    assert classify_availability("c", {"statistics": {}, "status": {"madeForKids": False}}, 200)["comment_status"] == "disabled_other"
    assert classify_availability("d", {"statistics": {}, "status": {}}, 200)["comment_status"] == "unknown"
    assert classify_availability("e", None, 200)["comment_status"] == "unavailable"
    assert classify_availability("f", None, 500)["comment_status"] == "api_error"


def test_zero_comments_is_not_missing():
    r = classify_availability("g", {"statistics": {"commentCount": "0"}, "status": {"madeForKids": False}}, 200)
    assert r["comment_status"] == "available"
