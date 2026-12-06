"""Former titles from page moves (title-history amendment 2, Phase 2 step 6d).

The redirect method finds only titles that redirect to the article *today*. A
former title that now holds something else (a disambiguation page, another
article) is missed, so the series' views under that title before the move are
lost. Example found in the data: en "Little Britain (TV series)" had 93 views
in 2016 and 211,088 in 2025.

Method:
1. Candidates: walk the article's revisions from 2015-07 to now. A move leaves
   a revision whose edit summary links the old and the new title, in that order
   ([[Old]] ... [[New]]). The wording is in the wiki's language, so only the two
   links are used, never the words.
2. Verification: every candidate is checked against the move log of the old
   title (list=logevents, letype=move). Only a logged move from Old to New in
   the main namespace is used; its log timestamp is the move date.
3. Use:
   - former title that is today an INCLUDED redirect: already counted, nothing added;
   - former title that is today a redirect EXCLUDED by the review: overridden to
     included (a logged former title of the article is the same work);
   - former title that is no longer a redirect to the article: its views count
     only for months up to and including the month of the move.
"""
from __future__ import annotations

import re
from datetime import datetime

_LINK = re.compile(r"\[\[:?([^\[\]|#]+)(?:#[^\[\]|]*)?(?:\|[^\[\]]*)?\]\]")


def norm(title: str) -> str:
    t = " ".join(title.replace("_", " ").split())
    return t[:1].upper() + t[1:] if t else t


def parse_revisions(payload: dict) -> tuple[list[dict], dict | None]:
    """prop=revisions (formatversion=2, one page) -> [{timestamp, comment}], continue."""
    revs = []
    for page in (payload.get("query") or {}).get("pages", []):
        for r in page.get("revisions", []) or []:
            revs.append({"timestamp": r.get("timestamp", ""), "comment": r.get("comment", "") or ""})
    return revs, payload.get("continue")


def move_candidates(current_title: str, revisions: list[dict]) -> list[dict]:
    """Walk newest -> oldest; a summary whose first two links are (X, title already in
    the chain) proposes a move X -> that title."""
    chain = {norm(current_title)}
    out = []
    for r in revisions:
        links = [norm(x) for x in _LINK.findall(r["comment"])]
        if len(links) >= 2 and links[1] in chain and links[0] not in chain:
            out.append({"old": links[0], "new": links[1], "rev_timestamp": r["timestamp"]})
            chain.add(links[0])
    return out


def verify_move(candidate: dict, log_payload: dict) -> dict | None:
    """list=logevents for the old title -> the matching logged move, or None."""
    for e in (log_payload.get("query") or {}).get("logevents", []):
        p = e.get("params") or {}
        if (e.get("type") == "move" and e.get("ns") == 0 and p.get("target_ns", 0) == 0
                and norm(p.get("target_title", "")) == candidate["new"]
                and norm(e.get("title", "")) == candidate["old"]):
            return {**candidate, "moved_at": e.get("timestamp", "")}
    return None


def classify_moves(moves: list[dict], redirects: list[dict]) -> list[dict]:
    """Attach status per verified former title (see module docstring)."""
    red = {(r["project"], norm(r["redirect"]), r["qid"]): r for r in redirects}
    out = []
    for m in moves:
        r = red.get((m["project"], m["old"], m["qid"]))
        if r is None:
            status = "date_bounded"
        elif str(r.get("included")) == "True":
            status = "already_included_redirect"
        else:
            status = "override_excluded_redirect"
        out.append({**m, "status": status})
    return out


def month_of(ts: str) -> str:
    return datetime.strptime(ts[:10], "%Y-%m-%d").strftime("%Y-%m-01")
