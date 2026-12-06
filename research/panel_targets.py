"""Turn corpus entities + Wikidata sitelinks into pageview ingestion targets."""
from __future__ import annotations

from research.corpus_selection import qid


def project_from_site(site_uri: str) -> str:
    """'https://fr.wikipedia.org/' -> 'fr.wikipedia'"""
    host = site_uri.split("://", 1)[-1].strip("/")
    if not host.endswith(".wikipedia.org"):
        raise ValueError(f"not a Wikipedia site: {site_uri}")
    return host[: -len(".org")]


def targets_from_sitelinks(bindings: list[dict], corpus: dict[str, dict]) -> list[dict]:
    rows, seen = [], set()
    for b in bindings:
        q = qid(b["item"])
        if q not in corpus:
            continue
        proj = project_from_site(b["site"])
        key = (q, proj)
        if key in seen:
            continue
        seen.add(key)
        rows.append({"qid": q, "title": corpus[q]["title"], "cell": corpus[q]["cell"],
                     "project": proj, "lang": proj.split(".")[0], "article": b["title"]})
    rows.sort(key=lambda r: (r["cell"], r["qid"], r["project"]))
    return rows


def targets_from_entities(payload: dict, corpus: dict[str, dict]) -> list[dict]:
    """From a wbgetentities response with props=sitelinks/urls: one target per
    Wikipedia edition, project taken from the sitelink URL (handles editions
    whose site code differs from their domain)."""
    rows, seen = [], set()
    for q, ent in (payload.get("entities") or {}).items():
        if q not in corpus:
            continue
        for site, link in (ent.get("sitelinks") or {}).items():
            url = link.get("url") or ""
            if ".wikipedia.org/" not in url:
                continue  # wikiquote, commons, wikisource, etc.
            proj = project_from_site(url.split("/wiki/")[0] + "/")
            if (q, proj) in seen:
                continue
            seen.add((q, proj))
            rows.append({"qid": q, "title": corpus[q]["title"], "cell": corpus[q]["cell"],
                         "project": proj, "lang": proj.split(".")[0], "article": link["title"]})
    rows.sort(key=lambda r: (r["cell"], r["qid"], r["project"]))
    return rows
