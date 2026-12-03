"""Multi-stage title matcher with explicit evidence and ambiguity flags.

Stages (each runs only on items unresolved by earlier stages):
  1. exact_id       : shared external identifier
  2. exact_norm     : equal after normalisation
  3. fuzzy_token    : rapidfuzz token_set_ratio >= threshold, with margin check
Nothing below the threshold is forced: it is returned as unresolved.
An item is ambiguous when the best and second-best fuzzy scores are within
`ambiguity_margin`; ambiguous items are sent to review, not auto-accepted.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Optional

from rapidfuzz import fuzz

BOILERPLATE = re.compile(
    r"\b(official|full episode|episodes?|compilation|clip|hd|mr\.? ?bean|funny|classic|"
    r"the animated series|cartoon|series \d+|season \d+|part \d+)\b", re.I)


def normalise(title: str) -> str:
    t = unicodedata.normalize("NFKC", title).casefold()
    t = t.replace("&", " and ")
    t = BOILERPLATE.sub(" ", t)
    t = re.sub(r"[^\w\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


@dataclass(frozen=True)
class Candidate:
    entity_id: str
    title: str
    external_ids: tuple = ()


@dataclass
class Match:
    item_id: str
    item_title: str
    entity_id: Optional[str]
    method: str
    confidence: float
    evidence: dict = field(default_factory=dict)
    ambiguous: bool = False
    verification_status: str = "unverified"

    @property
    def resolved(self) -> bool:
        return self.entity_id is not None and not self.ambiguous


def match_one(item_id: str, title: str, candidates: list[Candidate], external_ids: tuple = (),
              threshold: float = 88.0, ambiguity_margin: float = 3.0) -> Match:
    for c in candidates:
        if set(external_ids) & set(c.external_ids):
            return Match(item_id, title, c.entity_id, "exact_id", 1.0,
                         {"shared_ids": sorted(set(external_ids) & set(c.external_ids))})
    n = normalise(title)
    exact = [c for c in candidates if normalise(c.title) == n and n]
    if len(exact) == 1:
        return Match(item_id, title, exact[0].entity_id, "exact_norm", 0.99, {"normalised": n})
    if len(exact) > 1:
        return Match(item_id, title, None, "exact_norm", 0.0,
                     {"normalised": n, "tied": [c.entity_id for c in exact]}, ambiguous=True)
    scored = sorted(((fuzz.token_set_ratio(n, normalise(c.title)), c) for c in candidates),
                    key=lambda x: -x[0])
    if not scored or scored[0][0] < threshold:
        best = scored[0] if scored else (0, None)
        return Match(item_id, title, None, "unresolved", 0.0,
                     {"best_score": best[0], "best_candidate": best[1].entity_id if best[1] else None})
    top, second = scored[0], (scored[1] if len(scored) > 1 else (0, None))
    amb = (top[0] - second[0]) < ambiguity_margin
    return Match(item_id, title, None if amb else top[1].entity_id, "fuzzy_token", round(top[0] / 100, 3),
                 {"score": top[0], "runner_up": second[1].entity_id if second[1] else None,
                  "runner_up_score": second[0]}, ambiguous=amb)


@dataclass
class Evaluation:
    n_items: int
    n_resolved: int
    coverage: float          # share of items the matcher committed to (says nothing about accuracy)
    precision: float         # of committed matches, share correct
    recall: float            # of items with a true match, share matched correctly
    f1: float
    ambiguity_rate: float
    false_positives: list
    false_negatives: list
    unresolved: list


def evaluate(matches: list[Match], gold: dict[str, Optional[str]]) -> Evaluation:
    """gold: item_id -> true entity id (None if the item truly has no match).
    Only items present in `gold` (human-reviewed) are scored."""
    scored = [m for m in matches if m.item_id in gold]
    committed = [m for m in scored if m.resolved]
    tp = [m for m in committed if gold[m.item_id] == m.entity_id]
    fp = [m for m in committed if gold[m.item_id] != m.entity_id]
    positives = [m for m in scored if gold[m.item_id] is not None]
    fn = [m for m in positives if not (m.resolved and m.entity_id == gold[m.item_id])]
    p = len(tp) / len(committed) if committed else 0.0
    r = len(tp) / len(positives) if positives else 0.0
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    return Evaluation(len(scored), len(committed), len(committed) / len(scored) if scored else 0.0,
                      round(p, 4), round(r, 4), round(f1, 4),
                      sum(m.ambiguous for m in scored) / len(scored) if scored else 0.0,
                      [m.item_id for m in fp], [m.item_id for m in fn],
                      [m.item_id for m in scored if not m.resolved])
