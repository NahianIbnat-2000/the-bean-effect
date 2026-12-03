"""Public-export validation. Runs before anything is copied to the website.

An export directory passes only if EVERY file:
  1. has a lineage manifest that resolves fully to Bronze inputs;
  2. depends only on (source, category) pairs whose `public_export` decision is permitted;
  3. contains no field listed as restricted in the registry, and none of the
     globally forbidden field names (comment text, author identifiers, IMDb rating columns);
and the export's ATTRIBUTION.json lists the attribution text of every
category that requires attribution.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from compliance.decision import evaluate
from compliance.lineage import SUFFIX, resolve_bronze_inputs
from compliance.registry import Registry

FORBIDDEN_FIELDS = {
    # YouTube comment and user fields
    "textDisplay", "textOriginal", "authorDisplayName", "authorChannelId", "authorProfileImageUrl",
    "comment_text", "author", "author_id",
    # IMDb ratings
    "averageRating", "numVotes", "imdb_rating", "imdb_votes",
    # Wikipedia article text (licence review pending)
    "extract", "extract_html",
}
ATTRIBUTION_FILE = "ATTRIBUTION.json"
EXEMPT = {ATTRIBUTION_FILE, "MANIFEST.json"}


@dataclass
class ExportResult:
    ok: bool
    files_checked: int = 0
    violations: list[str] = field(default_factory=list)
    categories: set = field(default_factory=set)


def _field_names(path: Path) -> set[str]:
    if path.suffix == ".json":
        names: set[str] = set()

        def walk(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    names.add(str(k)); walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(json.loads(path.read_text()))
        return names
    if path.suffix == ".parquet":
        import pyarrow.parquet as pq
        return set(pq.read_schema(path).names)
    if path.suffix == ".csv":
        return set(path.read_text().splitlines()[0].split(","))
    return set()


def validate_export(data_root: Path, export_dir: Path, registry: Registry) -> ExportResult:
    res = ExportResult(ok=False)
    files = [f for f in export_dir.rglob("*") if f.is_file() and not f.name.endswith(SUFFIX)
             and f.name not in EXEMPT]
    for f in files:
        res.files_checked += 1
        rel = f.relative_to(export_dir)
        try:
            inputs = resolve_bronze_inputs(data_root, f)
        except FileNotFoundError:
            res.violations.append(f"{rel}: missing lineage (unknown provenance)")
            continue
        if not inputs:
            res.violations.append(f"{rel}: lineage has no source inputs")
        for b in inputs:
            d = evaluate(registry, b.source_id, b.data_category, "public_export")
            res.categories.add((b.source_id, b.data_category))
            if not d.permitted:
                res.violations.append(f"{rel}: {b.source_id}.{b.data_category} public_export={d.verdict.value}")
            if registry.has(b.source_id, b.data_category):
                restricted = set(registry.category(b.source_id, b.data_category).restricted_fields)
                hit = restricted & _field_names(f)
                if hit:
                    res.violations.append(f"{rel}: restricted fields {sorted(hit)}")
        bad = FORBIDDEN_FIELDS & _field_names(f)
        if bad:
            res.violations.append(f"{rel}: forbidden fields {sorted(bad)}")

    needed = {}
    for sid, cat in res.categories:
        if registry.has(sid, cat):
            pol = registry.category(sid, cat)
            if pol.attribution_required:
                needed[f"{sid}.{cat}"] = pol.attribution_text
    attr_path = export_dir / ATTRIBUTION_FILE
    have = json.loads(attr_path.read_text()) if attr_path.exists() else {}
    for k, text in needed.items():
        if have.get(k) != text:
            res.violations.append(f"attribution missing or altered for {k}")
    res.ok = not res.violations and res.files_checked > 0
    if res.files_checked == 0:
        res.violations.append("export is empty")
    return res


def write_attribution(export_dir: Path, registry: Registry, categories: set[tuple[str, str]]) -> Path:
    out = {}
    for sid, cat in sorted(categories):
        pol = registry.category(sid, cat)
        if pol.attribution_required:
            out[f"{sid}.{cat}"] = pol.attribution_text
    p = export_dir / ATTRIBUTION_FILE
    p.write_text(json.dumps(out, indent=2, sort_keys=True))
    return p
