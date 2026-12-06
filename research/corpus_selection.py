"""Corpus selection logic (protocol v1 + amendments 1 and 2). Pure functions, no network.

Inputs are parsed SPARQL bindings; outputs are rows for the selection log,
the seed check and the human coding shortlist.
"""
from __future__ import annotations

import csv
import statistics
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Optional

PERIOD = (date(1970, 1, 1), date(2015, 12, 31))
MIN_WIKIPEDIA_EDITIONS = 6          # English + at least 5 others
CELL_SHORTLIST = 15                 # candidates per 2x2 cell sent to human coding
SLAPSTICK_IDS = {"Q624771", "Q131994264"}
CHILDREN_CONCEPTS = ("children's television series", "children's television", "preschool television",
                     "children's animated series", "children's comedy")


@dataclass
class ChosenIds:
    tv_class: str
    animated: list[str]
    genres: list[str]
    atkinson: str
    uk: str
    no_language: list[str] = field(default_factory=list)
    children: list[str] = field(default_factory=list)
    season_class: Optional[str] = None

    @classmethod
    def from_csv(cls, path: Path) -> "ChosenIds":
        rows = [r for r in csv.DictReader(path.open(encoding="utf-8")) if r["chosen"].strip().lower() == "y"]
        by: dict[str, list[str]] = {}
        for r in rows:
            by.setdefault(r["concept"], []).append(r["qid"])

        def one(concept, required=True):
            v = by.get(concept, [])
            if len(v) != 1:
                if not required and not v:
                    return None
                raise ValueError(f"exactly one chosen ID needed for {concept!r}, found {v}")
            return v[0]

        genres = [q for c in ("comedy", "comedy television series", "sitcom", "sketch comedy", "slapstick",
                              "television comedy") for q in by.get(c, [])]
        animated = by.get("animated series", []) + by.get("animated television series", [])
        if not genres or not animated:
            raise ValueError("no genre or animated IDs chosen")
        return cls(one("television series"), animated, genres, one("Rowan Atkinson"), one("United Kingdom"),
                   no_language=by.get("no linguistic content", []),
                   children=[q for c in CHILDREN_CONCEPTS for q in by.get(c, [])],
                   season_class=one("television series season", required=False))


def qid(uri: str) -> str:
    return uri.rsplit("/", 1)[-1]


def parse_date(v: Optional[str]) -> Optional[date]:
    if not v:
        return None
    try:
        return date.fromisoformat(v[:10])
    except ValueError:
        return None


def _bool(v) -> bool:
    return str(v).lower() in {"true", "1"}


def _split(v) -> set[str]:
    return set(filter(None, (v or "").split("|")))


@dataclass
class Entity:
    qid: str
    label: str
    en_title: str
    start: Optional[date]
    origins: set[str]
    genres: set[str]
    wp_links: int = 0
    animated: bool = False
    atkinson: bool = False
    is_tv: bool = True
    is_season: bool = False
    langs: set[str] = field(default_factory=set)
    parents: set[str] = field(default_factory=set)
    part_of_pool_item: Optional[str] = None
    seed_label: Optional[str] = None
    checks: dict = field(default_factory=dict)
    uk: bool = False
    children: bool = False
    nonverbal_signal: str = ""
    review_flags: list = field(default_factory=list)

    @property
    def name(self) -> str:
        """Label, falling back to the English article title when Wikidata has no English label."""
        return self.label if self.label and self.label != self.qid else (self.en_title or self.qid)

    def evaluate(self, ids: ChosenIds) -> None:
        self.checks = {
            "c1_tv_series": self.is_tv,
            "c2_comedy_genre": bool(self.genres & set(ids.genres)),
            "c3_period": self.start is not None and PERIOD[0] <= self.start <= PERIOD[1],
            "c4_coverage": bool(self.en_title) and self.wp_links >= MIN_WIKIPEDIA_EDITIONS,
            "c6_not_season_or_part": not self.is_season and self.part_of_pool_item is None,
        }
        self.uk = ids.uk in self.origins
        self.children = bool(self.genres & set(ids.children))
        sig = []
        if self.langs & set(ids.no_language):
            sig.append("no_linguistic_content")
        if self.genres & SLAPSTICK_IDS:
            sig.append("slapstick")
        if (self.seed_label or "").endswith("nonverbal"):
            sig.append("seed")
        self.nonverbal_signal = "|".join(sig)

    @property
    def eligible(self) -> bool:
        return all(self.checks.values())

    @property
    def fail_reasons(self) -> str:
        names = {"c1_tv_series": "not a TV series", "c2_comedy_genre": "no chosen comedy genre",
                 "c3_period": "no date" if self.start is None else "first broadcast outside 1970-2015",
                 "c4_coverage": f"only {self.wp_links} Wikipedia editions",
                 "c6_not_season_or_part": ("season item" if self.is_season
                                           else f"part of {self.part_of_pool_item}")}
        return "; ".join(names[k] for k, ok in self.checks.items() if not ok)


def merge_attributes(entities: dict[str, Entity], attr_bindings: list[dict]) -> None:
    for b in attr_bindings:
        e = entities.get(qid(b["item"]))
        if e is None:
            continue
        e.wp_links = int(b.get("wpLinks", 0))
        e.animated = _bool(b.get("animated"))
        e.atkinson = _bool(b.get("atkinson"))
        e.is_tv = _bool(b.get("isTv", "true"))
        e.is_season = _bool(b.get("isSeason", "false"))
        e.genres |= _split(b.get("allGenres"))
        e.langs |= _split(b.get("langs"))
        e.parents |= _split(b.get("parents"))


def mark_parts(entities: dict[str, Entity]) -> None:
    """An item that is part of another item in the same pool (P179/P361) is a
    season or sub-series of that franchise and is excluded (amendment 2)."""
    for e in entities.values():
        hit = sorted(p for p in e.parents if p in entities and p != e.qid)
        e.part_of_pool_item = hit[0] if hit else None


def entities_from_pool(bindings: list[dict]) -> dict[str, Entity]:
    out: dict[str, Entity] = {}
    for b in bindings:
        q = qid(b["item"])
        e = out.get(q)
        if e is None:
            out[q] = Entity(q, b.get("itemLabel", q), b.get("enTitle", ""), parse_date(b.get("start")),
                            _split(b.get("origins")), _split(b.get("genres")))
        else:
            e.genres |= _split(b.get("genres"))
    return out


def flag_outliers(entities: list[Entity]) -> None:
    """Edition counts can be inflated by mass-created stubs; the top 5% of
    eligible items by editions are flagged for a human sanity check."""
    elig = sorted(e.wp_links for e in entities if e.eligible)
    if len(elig) < 20:
        return
    cut = statistics.quantiles(elig, n=20)[-1]
    for e in entities:
        if e.eligible and e.wp_links >= cut:
            e.review_flags.append(f"editions>=p95 ({cut:.0f}): check for stub inflation")


def stratify(entities: list[Entity]) -> dict[str, list[Entity]]:
    """S1: every eligible Rowan Atkinson series. 2x2 cells (excluding S1):
    non-verbal candidates (any origin, needs a non-verbal signal) and verbal
    candidates (UK origin, no non-verbal signal), each split by children's flag."""
    elig = [e for e in entities if e.eligible]
    rank = lambda xs: sorted(xs, key=lambda e: (-e.wp_links, e.name))  # noqa: E731
    rest = [e for e in elig if not e.atkinson]
    nv = [e for e in rest if e.nonverbal_signal]
    v = [e for e in rest if not e.nonverbal_signal and e.uk]
    return {
        "S1_atkinson": rank([e for e in elig if e.atkinson]),
        "NV_adult": rank([e for e in nv if not e.children])[:CELL_SHORTLIST],
        "NV_children": rank([e for e in nv if e.children])[:CELL_SHORTLIST],
        "V_adult_uk": rank([e for e in v if not e.children])[:CELL_SHORTLIST],
        "V_children_uk": rank([e for e in v if e.children])[:CELL_SHORTLIST],
    }


def log_rows(entities: list[Entity], strata: dict[str, list[Entity]], query_hash: str, retrieved: str) -> list[dict]:
    member: dict[str, list[str]] = {}
    for s, xs in strata.items():
        for e in xs:
            member.setdefault(e.qid, []).append(s)
    rows = []
    for e in sorted(entities, key=lambda e: (-e.wp_links, e.name)):
        rows.append({
            "qid": e.qid, "label": e.name, "en_title": e.en_title,
            "first_broadcast": e.start.isoformat() if e.start else "", "wikipedia_editions": e.wp_links,
            "uk_origin": e.uk, "animated": e.animated, "children": e.children, "atkinson": e.atkinson,
            "nonverbal_signal": e.nonverbal_signal, **e.checks,
            "eligible": e.eligible, "fail_reasons": e.fail_reasons, "review_flags": "; ".join(e.review_flags),
            "shortlists": "|".join(member.get(e.qid, [])), "query_hash": query_hash, "retrieved_at": retrieved,
        })
    return rows
