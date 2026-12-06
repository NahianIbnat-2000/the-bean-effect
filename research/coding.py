"""Human coding of the corpus shortlist (protocol amendment 3).

One coder. The coding sheet is BLIND: it shows no mechanical cell, flag or
edition count, and items appear in a random order fixed by a recorded seed.
The coder supplies two codes per item and a short evidence quote.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

DIALOGUE = {"verbal", "nonverbal", "mixed", "unsure"}
AUDIENCE = {"children", "adult_general", "unsure"}
MAX_PER_CELL = 10
MAX_QUOTE_WORDS = 25
SHEET_COLUMNS = ["item_no", "qid", "title", "wikipedia_url", "wikipedia_summary",
                 "dialogue_code", "audience_code", "evidence_quote", "exclude_reason", "note"]


def title_with_year(label: str, first_broadcast: str) -> str:
    return f"{label} ({first_broadcast[:4]})" if first_broadcast else label


def build_sheet(shortlist: list[dict], summaries: dict[str, dict], seed: int) -> list[dict]:
    """One row per unique item, shuffled; no cell, flags or edition counts."""
    seen, items = set(), []
    for r in shortlist:
        if r["qid"] in seen:
            continue
        seen.add(r["qid"])
        items.append(r)
    random.Random(seed).shuffle(items)
    out = []
    for i, r in enumerate(items, 1):
        s = summaries.get(r["qid"], {})
        extract = " ".join((s.get("extract") or "").split())
        out.append({"item_no": i, "qid": r["qid"], "title": title_with_year(r["label"], r.get("first_broadcast", "")),
                    "wikipedia_url": s.get("url") or f"https://en.wikipedia.org/wiki/{r['en_title'].replace(' ', '_')}",
                    "wikipedia_summary": extract[:700] or "(summary not retrieved: open the URL)",
                    "dialogue_code": "", "audience_code": "", "evidence_quote": "", "exclude_reason": "", "note": ""})
    return out


@dataclass
class CodeError:
    item_no: str
    title: str
    problem: str


def validate(rows: list[dict]) -> list[CodeError]:
    errs = []
    for r in rows:
        t, n = r.get("title", ""), str(r.get("item_no", ""))
        if (r.get("exclude_reason") or "").strip():
            continue  # an excluded item needs only its reason
        d, a = (r.get("dialogue_code") or "").strip().lower(), (r.get("audience_code") or "").strip().lower()
        if d not in DIALOGUE:
            errs.append(CodeError(n, t, f"dialogue_code must be one of {sorted(DIALOGUE)}, got {d!r}"))
        if a not in AUDIENCE:
            errs.append(CodeError(n, t, f"audience_code must be one of {sorted(AUDIENCE)}, got {a!r}"))
        q = (r.get("evidence_quote") or "").strip()
        if d in {"verbal", "nonverbal"} and not q:
            errs.append(CodeError(n, t, "evidence_quote required for verbal/nonverbal"))
        if len(q.split()) > MAX_QUOTE_WORDS:
            errs.append(CodeError(n, t, f"evidence_quote over {MAX_QUOTE_WORDS} words"))
    return errs


def cell_for(dialogue: str, audience: str, uk: bool, atkinson: bool) -> tuple[str | None, str]:
    """Returns (cell, reason). Rowan Atkinson series always go to S1."""
    if atkinson:
        return "S1_atkinson", "Rowan Atkinson in cast"
    if dialogue in {"mixed", "unsure"} or audience == "unsure":
        return None, f"coded {dialogue}/{audience}: not assigned to a cell"
    aud = "children" if audience == "children" else "adult"
    if dialogue == "nonverbal":
        return f"NV_{aud}", "coded non-verbal"
    if not uk:
        return None, "coded verbal but verbal cells require UK origin"
    return f"V_{aud}_uk", "coded verbal, UK origin"


def assign(coded: list[dict], log_by_qid: dict[str, dict]) -> list[dict]:
    """Map codes to cells; keep the top MAX_PER_CELL per 2x2 cell by Wikipedia editions."""
    rows = []
    for r in coded:
        info = log_by_qid.get(r["qid"], {})
        uk = str(info.get("uk_origin")).lower() == "true"
        atk = str(info.get("atkinson")).lower() == "true"
        eds = int(info.get("wikipedia_editions") or 0)
        excl = (r.get("exclude_reason") or "").strip()
        if excl:
            cell, why = None, f"excluded by coder: {excl}"
        else:
            cell, why = cell_for(r["dialogue_code"].strip().lower(), r["audience_code"].strip().lower(), uk, atk)
        rows.append({"qid": r["qid"], "title": r["title"], "dialogue_code": r.get("dialogue_code", ""),
                     "audience_code": r.get("audience_code", ""), "evidence_url": r.get("wikipedia_url", ""),
                     "evidence_quote": r.get("evidence_quote", ""), "uk_origin": uk, "atkinson": atk,
                     "wikipedia_editions": eds, "cell": cell or "", "reason": why, "in_corpus": False})
    for cell in {r["cell"] for r in rows if r["cell"]}:
        members = sorted((r for r in rows if r["cell"] == cell), key=lambda r: (-r["wikipedia_editions"], r["title"]))
        keep = members if cell == "S1_atkinson" else members[:MAX_PER_CELL]
        for r in members:
            r["in_corpus"] = r in keep
            if not r["in_corpus"]:
                r["reason"] += f"; cell full (top {MAX_PER_CELL} by editions kept)"
    return rows
