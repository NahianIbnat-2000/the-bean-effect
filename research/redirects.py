"""Redirect resolution for title history (Phase 2, step 6).

A pageview of a redirect is recorded for the redirect title, not the target,
so total attention to an article = its own views + views of titles that
redirect to it. A renamed article's former title is such a redirect, so this
also recovers pre-rename history.

Rule (documented in docs/research/title_history.md): redirects that point to a
SECTION of the article (a fragment, e.g. a character's section) are excluded,
because they mark attention to a sub-topic, not to the series.
"""
from __future__ import annotations


def parse_redirects(payload: dict) -> tuple[list[dict], dict | None]:
    """MediaWiki action=query&prop=redirects (formatversion=2) -> rows, continue token.
    Rows: {target, redirect, fragment}."""
    rows = []
    query = payload.get("query") or {}
    norm = {n["to"]: n["from"] for n in query.get("normalized", [])}
    for page in query.get("pages", []):
        target = page.get("title")
        for r in page.get("redirects", []) or []:
            rows.append({"target": target, "requested_as": norm.get(target, target),
                         "redirect": r["title"], "fragment": r.get("fragment", "")})
    return rows, payload.get("continue")


def redirect_targets(rows: list[dict], panel: list[dict], project: str) -> list[dict]:
    """Attach panel identifiers; drop section redirects; one row per (qid, project, redirect)."""
    by_title = {(t["project"], t["article"].replace("_", " ")): t for t in panel}
    out, seen = [], set()
    for r in rows:
        t = by_title.get((project, r["target"])) or by_title.get((project, r["requested_as"]))
        if t is None:
            continue
        key = (t["qid"], project, r["redirect"])
        if key in seen:
            continue
        seen.add(key)
        out.append({"qid": t["qid"], "title": t["title"], "cell": t["cell"], "project": project,
                    "target_article": t["article"], "redirect": r["redirect"],
                    "section_redirect": bool(r["fragment"]), "included": not r["fragment"]})
    return out
