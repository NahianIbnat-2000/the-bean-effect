"""Redirect classification (title-history amendment 1, Phase 2 step 6b).

The first title-history run included every whole-article redirect. The
per-redirect audit showed that some of them name a different thing that has no
article of its own in that edition: a sequel series (Yes, Prime Minister), a
person (Silvio Mazzola), a company (Trickfilmstudio), a character (Annie
Hacker), an in-universe concept (Silicon Heaven) or a sub-topic list (Little
Britain locations). Their views are attention to that thing, not to the series.

Rule:
1. A redirect whose normalised form equals, or is a near spelling of, a known
   name of the series (any Wikidata label or alias in any language, or any
   Wikipedia article title of the series) is a variant of the series name and
   is included automatically.
2. Every other redirect with at least `min_views` total views goes to a review
   sheet coded by hand. Only `same_work` is included.
3. Other redirects below `min_views` are excluded (conservative default); the
   views dropped this way are reported.
4. High-impact redirects always get human eyes: any redirect whose views reach
   `review_share` of its series' article views goes to the sheet even when its
   name matches (a Wikidata alias can itself name a sequel).

The review sheet is blind to views, so the coding cannot follow traffic.
"""
from __future__ import annotations

import random
import re
import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher

INCLUDE_CODES = {"same_work", "keep"}
EXCLUDE_CODES = {"other_work", "person", "organisation", "character", "in_universe", "subtopic", "unsure", "exclude"}
# "keep" / "exclude" are accepted as short codes: they decide inclusion but do
# not record WHY a redirect was excluded (the note column can).
CODES = INCLUDE_CODES | EXCLUDE_CODES
NEAR_SPELLING = 0.85
SHEET_COLUMNS = ["item_no", "series", "project", "redirect", "points_to", "redirect_url", "code", "note"]

_PAREN = re.compile(r"\s*[\(\[（].*?[\)\]）]\s*")


def normalise(title: str) -> str:
    """Casefold, drop a trailing disambiguator in brackets, strip accents and
    every character that is not a letter or digit (works for any script)."""
    t = _PAREN.sub(" ", title.replace("_", " "))
    t = unicodedata.normalize("NFKD", t.casefold())
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return "".join(ch for ch in t if ch.isalnum())


def series_names(entity: dict, articles: list[str]) -> set[str]:
    """Normalised known names: Wikidata labels + aliases (all languages) + article titles."""
    names = set()
    for lab in (entity.get("labels") or {}).values():
        names.add(normalise(lab["value"]))
    for aliases in (entity.get("aliases") or {}).values():
        for a in aliases:
            names.add(normalise(a["value"]))
    for a in articles:
        names.add(normalise(a))
    names.discard("")
    return names


def name_match(redirect: str, names: set[str]) -> str:
    """'exact', 'near' or '' (no match)."""
    r = normalise(redirect)
    if not r:
        return ""
    if r in names:
        return "exact"
    if len(r) >= 6 and any(SequenceMatcher(None, r, n).ratio() >= NEAR_SPELLING for n in names if len(n) >= 6):
        return "near"
    return ""


REVIEW_SHARE = 0.01


def classify(redirects: list[dict], names: dict[str, set[str]], views: dict[tuple, int],
             min_views: int, series_views: dict[str, int] | None = None,
             review_share: float = REVIEW_SHARE) -> list[dict]:
    """Adds match_basis and status ('auto_variant', 'review', 'auto_minor_excluded')."""
    series_views = series_views or {}
    out = []
    for r in redirects:
        if r.get("section_redirect") in (True, "True"):
            continue  # already excluded by the section rule
        m = name_match(r["redirect"], names.get(r["qid"], set()))
        v = views.get((r["project"], r["redirect"].replace(" ", "_")), 0)
        big = v >= min_views and v >= review_share * series_views.get(r["qid"], 0) > 0
        if big:
            status = "review"
        elif m:
            status = "auto_variant"
        else:
            status = "review" if v >= min_views else "auto_minor_excluded"
        out.append({**r, "match_basis": m or "none", "status": status, "views_total": v})
    return out


def build_sheet(classified: list[dict], seed: int) -> list[dict]:
    """Blind sheet: review items only, no views, shuffled with a recorded seed."""
    items = [r for r in classified if r["status"] == "review"]
    random.Random(seed).shuffle(items)
    return [{"item_no": i, "series": r["title"], "project": r["project"], "redirect": r["redirect"],
             "points_to": r["target_article"].replace("_", " "),
             "redirect_url": f"https://{r['project']}.org/w/index.php?title="
                             f"{r['redirect'].replace(' ', '_')}&redirect=no",
             "code": "", "note": ""} for i, r in enumerate(items, 1)]


@dataclass
class ReviewError:
    item_no: str
    redirect: str
    problem: str


def validate(rows: list[dict]) -> list[ReviewError]:
    errs = []
    for r in rows:
        c = (r.get("code") or "").strip().lower()
        if c not in CODES:
            errs.append(ReviewError(str(r.get("item_no")), r.get("redirect", ""),
                                    f"code must be one of {sorted(CODES)}, got {c!r}"))
    return errs


def apply(redirects: list[dict], classified: list[dict], sheet: list[dict]) -> list[dict]:
    """Final redirect_targets rows with redirect_class and the new `included` flag."""
    by_key = {(c["qid"], c["project"], c["redirect"]): c for c in classified}
    codes = {(s["project"], s["redirect"], s["series"]): s["code"].strip().lower() for s in sheet}
    out = []
    for r in redirects:
        key = (r["qid"], r["project"], r["redirect"])
        c = by_key.get(key)
        if c is None:  # section redirect
            cls, inc = "section", False
        elif c["status"] == "auto_variant":
            cls, inc = f"name_variant_{c['match_basis']}", True
        elif c["status"] == "auto_minor_excluded":
            cls, inc = "unreviewed_minor", False
        else:
            code = codes.get((r["project"], r["redirect"], r["title"]), "unsure")
            cls, inc = code, code in INCLUDE_CODES
        out.append({**r, "redirect_class": cls, "included": inc})
    return out
