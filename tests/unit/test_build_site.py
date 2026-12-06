"""Phase 4: the website build is gated by the policy registry."""
import pytest

import scripts.build_site as bs
from compliance.registry import load_registry


def test_all_published_datasets_are_cleared():
    attributions, report = bs.check_exports(load_registry())
    assert report and all(v == "allow" for *_, v in report)
    assert any("TVmaze" in t for _, t in attributions.values())  # CC BY-SA credit is carried


def test_build_stops_if_a_dataset_uses_a_blocked_source(monkeypatch):
    monkeypatch.setitem(bs.DATASETS, "imdb_ratings.json", ("synthetic", [("imdb", "ratings")]))
    with pytest.raises(SystemExit, match="public_export"):
        bs.check_exports(load_registry())
