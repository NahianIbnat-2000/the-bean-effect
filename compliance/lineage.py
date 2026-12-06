"""File-level lineage manifests.

Every derived artefact ``X`` (Silver/Gold Parquet, export JSON, cache file)
has a sidecar ``X.lineage.json``::

    {"artefact": "<relative path>", "created_at": ..., "run_id": ...,
     "inputs": [
        {"kind": "bronze", "source_id": ..., "data_category": ..., "partition": "<rel dir>"},
        {"kind": "derived", "path": "<rel path of another artefact>"}
     ]}

The Compliance Engine resolves lineage transitively to find (a) which
source categories an artefact depends on (export eligibility) and (b) which
artefacts must be deleted when a Bronze partition expires (cascade).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Optional

SUFFIX = ".lineage.json"


@dataclass(frozen=True)
class BronzeInput:
    source_id: str
    data_category: str
    partition: str  # path relative to data root


def lineage_path(artefact: Path) -> Path:
    return artefact.with_name(artefact.name + SUFFIX)


def write_lineage(data_root: Path, artefact: Path, run_id: str,
                  bronze_inputs: Iterable[BronzeInput] = (),
                  derived_inputs: Iterable[Path] = ()) -> Path:
    inputs = [{"kind": "bronze", "source_id": b.source_id, "data_category": b.data_category,
               "partition": b.partition} for b in bronze_inputs]
    inputs += [{"kind": "derived", "path": Path(p).resolve().relative_to(data_root.resolve()).as_posix()}
               for p in derived_inputs]
    doc = {"artefact": artefact.resolve().relative_to(data_root.resolve()).as_posix(),
           "created_at": datetime.now(timezone.utc).isoformat(), "run_id": run_id, "inputs": inputs}
    lp = lineage_path(artefact)
    lp.write_text(json.dumps(doc, indent=2, sort_keys=True))
    return lp


def read_lineage(artefact: Path) -> Optional[dict]:
    lp = lineage_path(artefact)
    return json.loads(lp.read_text()) if lp.exists() else None


def iter_artefacts(data_root: Path) -> Iterable[Path]:
    for lp in data_root.rglob(f"*{SUFFIX}"):
        yield lp.with_name(lp.name[: -len(SUFFIX)])


def resolve_bronze_inputs(data_root: Path, artefact: Path, _seen: Optional[set] = None) -> set[BronzeInput]:
    """All Bronze inputs an artefact depends on, following derived inputs.
    Raises if lineage is missing anywhere in the chain (unknown provenance)."""
    _seen = _seen if _seen is not None else set()
    key = str(artefact.resolve())
    if key in _seen:
        return set()
    _seen.add(key)
    doc = read_lineage(artefact)
    if doc is None:
        raise FileNotFoundError(f"no lineage manifest for {artefact}")
    out: set[BronzeInput] = set()
    for inp in doc["inputs"]:
        if inp["kind"] == "bronze":
            out.add(BronzeInput(inp["source_id"], inp["data_category"], inp["partition"].replace("\\", "/")))  # older Windows manifests
        elif inp["kind"] == "derived":
            out |= resolve_bronze_inputs(data_root, data_root / inp["path"], _seen)
        else:
            raise ValueError(f"unknown lineage input kind {inp['kind']!r}")
    return out
