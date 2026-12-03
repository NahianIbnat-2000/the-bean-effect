"""Load and validate the source policy registry and the approvals record."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, Optional

import jsonschema
import yaml

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "configs" / "policy_registry.yaml"

OPERATIONS = {
    "ingest", "internal_process", "temp_store", "retain", "aggregate",
    "derive_metric", "combine_cross_source", "combine_cross_owner",
    "public_export", "redistribute",
}
DECISIONS = {"allow", "allow_until", "block", "require_permission", "require_review"}

_CATEGORY_SCHEMA = {
    "type": "object",
    "required": ["licence", "policy_url", "policy_version", "last_verified",
                 "permission_status", "operations", "retention", "attribution",
                 "approval_dependencies", "deletion_procedure"],
    "properties": {
        "operations": {
            "type": "object",
            "propertyNames": {"enum": sorted(OPERATIONS)},
            "additionalProperties": {"enum": sorted(DECISIONS)},
        },
        "retention": {
            "type": "object",
            "required": ["max_days", "refresh_days"],
            "properties": {
                "max_days": {"type": ["integer", "null"], "minimum": 1},
                "refresh_days": {"type": ["integer", "null"], "minimum": 1},
            },
        },
        "attribution": {"type": "object", "required": ["required", "text"]},
        "approval_dependencies": {"type": "array", "items": {"type": "string"}},
    },
}
REGISTRY_SCHEMA = {
    "type": "object",
    "required": ["registry_version", "defaults", "sources"],
    "properties": {
        "defaults": {
            "type": "object",
            "properties": {
                "unknown_operation": {"const": "block"},
                "unknown_source": {"const": "block"},
            },
            "required": ["unknown_operation", "unknown_source"],
        },
        "sources": {
            "type": "object",
            "additionalProperties": {
                "type": "object",
                "required": ["data_categories"],
                "properties": {"data_categories": {
                    "type": "object", "additionalProperties": _CATEGORY_SCHEMA}},
            },
        },
    },
}


@dataclass(frozen=True)
class CategoryPolicy:
    source_id: str
    data_category: str
    licence: str
    policy_url: str
    policy_version: str
    last_verified: Optional[date]
    permission_status: str
    operations: dict[str, str]
    max_days: Optional[int]
    refresh_days: Optional[int]
    attribution_required: bool
    attribution_text: str
    approval_dependencies: tuple[str, ...]
    deletion_procedure: str
    restricted_fields: tuple[str, ...] = ()
    share_alike: bool = False


@dataclass
class Registry:
    version: str
    raw: dict[str, Any]
    approvals: dict[str, Any] = field(default_factory=dict)
    reviews: dict[str, Any] = field(default_factory=dict)

    def has(self, source_id: str, data_category: Optional[str] = None) -> bool:
        src = self.raw["sources"].get(source_id)
        if src is None:
            return False
        return data_category is None or data_category in src["data_categories"]

    def category(self, source_id: str, data_category: str) -> CategoryPolicy:
        c = self.raw["sources"][source_id]["data_categories"][data_category]
        return CategoryPolicy(
            source_id=source_id, data_category=data_category, licence=c["licence"],
            policy_url=c["policy_url"], policy_version=str(c["policy_version"]),
            last_verified=c["last_verified"], permission_status=c["permission_status"],
            operations=dict(c["operations"]), max_days=c["retention"]["max_days"],
            refresh_days=c["retention"]["refresh_days"],
            attribution_required=bool(c["attribution"]["required"]),
            attribution_text=c["attribution"]["text"],
            approval_dependencies=tuple(c["approval_dependencies"]),
            deletion_procedure=c["deletion_procedure"],
            restricted_fields=tuple(c.get("restricted_fields", [])),
            share_alike=bool(c.get("share_alike", False)),
        )

    def policy(self, source_id: str) -> CategoryPolicy:
        """First category of a source; convenience for provenance stamping."""
        first = next(iter(self.raw["sources"][source_id]["data_categories"]))
        return self.category(source_id, first)

    def approval_granted(self, name: str) -> bool:
        return (self.approvals.get(name) or {}).get("status") == "granted"

    def review_signed(self, source_id: str, category: str, operation: str) -> bool:
        return f"{source_id}.{category}.{operation}" in (self.reviews or {})

    def iter_categories(self):
        for sid, src in self.raw["sources"].items():
            for cat in src["data_categories"]:
                yield self.category(sid, cat)


def load_registry(path: Path = REGISTRY_PATH, approvals_path: Optional[Path] = None) -> Registry:
    raw = yaml.safe_load(path.read_text())
    jsonschema.validate(raw, REGISTRY_SCHEMA)
    ap_path = approvals_path or (ROOT / raw.get("approvals_file", "configs/approvals.yaml"))
    approvals, reviews = {}, {}
    if ap_path.exists():
        ap = yaml.safe_load(ap_path.read_text()) or {}
        approvals = ap.get("approvals") or {}
        reviews = ap.get("reviews") or {}
        for name, entry in approvals.items():
            if (entry or {}).get("status") == "granted" and not entry.get("evidence"):
                raise ValueError(f"approval {name!r} marked granted without evidence")
    return Registry(version=str(raw["registry_version"]), raw=raw, approvals=approvals, reviews=reviews)
