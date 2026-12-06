"""Selection rules on SYNTHETIC entities (no network)."""
import csv
from datetime import date

import pytest

from research.corpus_selection import (
    ChosenIds, Entity, entities_from_pool, flag_outliers, mark_parts, merge_attributes, stratify,
)

IDS = ChosenIds(tv_class="QTV", animated=["QA1", "QA2"], genres=["QCOM", "QSIT", "Q624771"], atkinson="QRA",
                uk="QUK", no_language=["QNOLANG"], children=["QKIDS"], season_class="QSEASON")


def ent(q, start=date(1990, 1, 1), genres=("QCOM",), links=10, origins=("QUK",), **kw):
    e = Entity(q, q.upper(), f"title {q}", start, set(origins), set(genres))
    e.wp_links = links
    for k, v in kw.items():
        setattr(e, k, v)
    e.evaluate(IDS)
    return e


def test_rules_and_reasons():
    assert ent("ok").eligible
    assert "outside 1970-2015" in ent("late", start=date(2019, 1, 1)).fail_reasons
    assert "no date" in ent("nodate", start=None).fail_reasons
    assert "no chosen comedy genre" in ent("drama", genres=("QDRAMA",)).fail_reasons
    assert "only 5 Wikipedia editions" in ent("small", links=5).fail_reasons
    assert "not a TV series" in ent("film", is_tv=False).fail_reasons
    assert "season item" in ent("s2", is_season=True).fail_reasons


def test_boundaries_inclusive():
    assert ent("a", start=date(1970, 1, 1)).eligible and ent("b", start=date(2015, 12, 31)).eligible
    assert ent("c", links=6).eligible


def test_part_of_another_pool_item_is_excluded():
    pool = {"QB": ent("QB"), "QB2": ent("QB2")}
    pool["QB2"].parents = {"QB", "QOTHER"}
    mark_parts(pool)
    for e in pool.values():
        e.evaluate(IDS)
    assert pool["QB"].eligible and not pool["QB2"].eligible and "part of QB" in pool["QB2"].fail_reasons


def test_nonverbal_signals_and_children_flag():
    e = ent("x", langs={"QNOLANG"}, genres=("QCOM", "QKIDS"))
    e.langs = {"QNOLANG"}; e.evaluate(IDS)
    assert e.nonverbal_signal == "no_linguistic_content" and e.children
    assert ent("y", genres=("Q624771",)).nonverbal_signal == "slapstick"
    s = ent("z"); s.seed_label = "provisional_nonverbal"; s.evaluate(IDS)
    assert s.nonverbal_signal == "seed"
    assert ent("anim", animated=True).nonverbal_signal == ""   # animated alone is NOT a non-verbal signal


def test_two_by_two_cells():
    def mk(q, **kw):
        e = ent(q, **{k: v for k, v in kw.items() if k not in ("langs",)})
        if "langs" in kw:
            e.langs = kw["langs"]; e.evaluate(IDS)
        return e
    xs = [mk("atk", atkinson=True), mk("nva", langs={"QNOLANG"}, origins=("QFR",)),
          mk("nvc", langs={"QNOLANG"}, genres=("QCOM", "QKIDS"), origins=("QCH",)),
          mk("va", links=40), mk("vc", genres=("QSIT", "QKIDS")), mk("us", origins=("QUS",)),
          mk("cartoon", animated=True, origins=("QUS",), links=99)]
    s = stratify(xs)
    names = {k: [e.qid for e in v] for k, v in s.items()}
    assert names == {"S1_atkinson": ["atk"], "NV_adult": ["nva"], "NV_children": ["nvc"],
                     "V_adult_uk": ["va"], "V_children_uk": ["vc"]}


def test_label_falls_back_to_english_title():
    e = Entity("Q16538", "Q16538", "South Park", None, set(), set())
    assert e.name == "South Park"


def test_outlier_flag_top_5_percent():
    xs = [ent(f"e{i}", links=10 + i) for i in range(40)]
    flag_outliers(xs)
    flagged = [e.qid for e in xs if e.review_flags]
    assert flagged and all(int(q[1:]) >= 37 for q in flagged)


def test_attribute_merge_and_pool_parse():
    pool = entities_from_pool([{"item": "http://www.wikidata.org/entity/Q1", "itemLabel": "X", "enTitle": "X",
                                "start": "1995-03-01T00:00:00Z", "origins": "QUK", "genres": "QSIT"}])
    merge_attributes(pool, [{"item": "http://www.wikidata.org/entity/Q1", "wpLinks": "33", "animated": "true",
                             "atkinson": "false", "isTv": "true", "isSeason": "false",
                             "allGenres": "QSIT|QKIDS", "langs": "QNOLANG", "parents": "Q9"}])
    e = pool["Q1"]; e.evaluate(IDS)
    assert e.wp_links == 33 and e.children and e.nonverbal_signal == "no_linguistic_content" and e.parents == {"Q9"}


def test_chosen_ids(tmp_path):
    p = tmp_path / "c.csv"
    base = [("comedy", "QCOM", "y"), ("animated series", "QA1", "y"), ("Rowan Atkinson", "QRA", "y"),
            ("United Kingdom", "QUK", "y")]
    with p.open("w", newline="") as f:
        w = csv.writer(f); w.writerow(["concept", "qid", "chosen"])
        w.writerows(base + [("television series", "QTV", "y"), ("television series", "QTV2", "y")])
    with pytest.raises(ValueError):
        ChosenIds.from_csv(p)
    with p.open("w", newline="") as f:
        w = csv.writer(f); w.writerow(["concept", "qid", "chosen"])
        w.writerows(base + [("television series", "QTV", "y"), ("no linguistic content", "QN", "y"),
                            ("children's television series", "QK", "y"), ("television series season", "QS", "y")])
    ids = ChosenIds.from_csv(p)
    assert ids.no_language == ["QN"] and ids.children == ["QK"] and ids.season_class == "QS"
