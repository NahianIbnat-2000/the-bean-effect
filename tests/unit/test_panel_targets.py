"""Panel target construction on SYNTHETIC sitelinks."""
import pytest

from research.panel_targets import project_from_site, targets_from_sitelinks


def test_project_from_site():
    assert project_from_site("https://fr.wikipedia.org/") == "fr.wikipedia"
    assert project_from_site("https://zh-yue.wikipedia.org/") == "zh-yue.wikipedia"
    with pytest.raises(ValueError):
        project_from_site("https://en.wikiquote.org/")


def test_targets_dedupe_and_filter():
    corpus = {"Q1": {"title": "Mr. Bean (1990)", "cell": "S1_atkinson"}}
    b = [{"item": "http://www.wikidata.org/entity/Q1", "site": "https://fr.wikipedia.org/", "title": "Mr. Bean"},
         {"item": "http://www.wikidata.org/entity/Q1", "site": "https://fr.wikipedia.org/", "title": "Mr. Bean"},
         {"item": "http://www.wikidata.org/entity/Q9", "site": "https://de.wikipedia.org/", "title": "X"}]
    rows = targets_from_sitelinks(b, corpus)
    assert rows == [{"qid": "Q1", "title": "Mr. Bean (1990)", "cell": "S1_atkinson",
                     "project": "fr.wikipedia", "lang": "fr", "article": "Mr. Bean"}]


def test_targets_from_entities_uses_urls_and_skips_other_wikis():
    from research.panel_targets import targets_from_entities
    corpus = {"Q1": {"title": "Mr. Bean (1990)", "cell": "S1_atkinson"}}
    payload = {"entities": {"Q1": {"sitelinks": {
        "frwiki": {"title": "Mr. Bean", "url": "https://fr.wikipedia.org/wiki/Mr._Bean"},
        "be_x_oldwiki": {"title": "Містэр Бін", "url": "https://be-tarask.wikipedia.org/wiki/X"},
        "enwikiquote": {"title": "Mr. Bean", "url": "https://en.wikiquote.org/wiki/Mr._Bean"}}},
        "Q9": {"sitelinks": {"dewiki": {"title": "X", "url": "https://de.wikipedia.org/wiki/X"}}}}}
    rows = targets_from_entities(payload, corpus)
    assert [r["project"] for r in rows] == ["be-tarask.wikipedia", "fr.wikipedia"]
    assert rows[0]["article"] == "Містэр Бін"
