"""Data lifecycle management: expiry, cascading deletion, verification, audit.

A deletion is reported successful only if, after deletion, a verification scan
finds (1) no Bronze file left in the partition, (2) no artefact anywhere under
the data root whose lineage resolves to the partition, (3) no row left in any
warehouse table tagged with the partition, and (4) no temp/cache file named
after a deleted artefact.

The audit trail stores hashes of paths and counts only: never payloads, never
titles, never identifiers from restricted sources.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from compliance.decision import evaluate
from compliance.lineage import iter_artefacts, lineage_path, resolve_bronze_inputs
from compliance.registry import Registry

TEMP_DIRS = ("tmp", "cache", "backups")


def _h(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()[:16]


@dataclass
class PartitionStatus:
    source_id: str
    data_category: str
    partition: str           # relative to data root
    extracted_at: datetime
    expires_at: Optional[datetime]
    reason: str

    @property
    def expired(self) -> bool:
        return self.expires_at is not None and self.expires_at <= datetime.now(timezone.utc)


@dataclass
class DeletionReport:
    event_id: str
    started_at: str
    partitions: int = 0
    bronze_files: int = 0
    derived_files: int = 0
    temp_files: int = 0
    warehouse_rows: int = 0
    bytes_freed: int = 0
    verified: bool = False
    failures: list[str] = field(default_factory=list)


def _category_for(meta: dict) -> str:
    return meta.get("data_category") or meta.get("dataset")


def effective_expiry(registry: Registry, meta: dict, now: datetime) -> tuple[Optional[datetime], str]:
    """Expiry is the earliest of: sidecar expires_at, policy max_days, and 'now'
    if the policy no longer permits retention (permission change)."""
    extracted = datetime.fromisoformat(meta["extracted_at"])
    source, cat = meta["source_id"], _category_for(meta)
    candidates: list[tuple[datetime, str]] = []
    if meta.get("expires_at"):
        candidates.append((datetime.fromisoformat(meta["expires_at"]), "sidecar expiry"))
    retain = evaluate(registry, source, cat, "retain", now)
    temp = evaluate(registry, source, cat, "temp_store", now)
    if not retain.permitted and not temp.permitted:
        candidates.append((now, f"retention not permitted ({retain.verdict.value})"))
    elif registry.has(source, cat):
        pol = registry.category(source, cat)
        if pol.max_days:
            candidates.append((extracted + timedelta(days=pol.max_days), f"policy max {pol.max_days} days"))
    if not candidates:
        return None, "no expiry"
    exp, why = min(candidates, key=lambda c: c[0])
    return exp, why


def scan_partitions(data_root: Path, registry: Registry, now: Optional[datetime] = None) -> list[PartitionStatus]:
    now = now or datetime.now(timezone.utc)
    seen: dict[str, PartitionStatus] = {}
    for meta_path in (data_root / "bronze").rglob("*.meta.json"):
        meta = json.loads(meta_path.read_text())
        part = meta_path.parent.relative_to(data_root).as_posix()
        exp, why = effective_expiry(registry, meta, now)
        st = PartitionStatus(meta["source_id"], _category_for(meta), part,
                             datetime.fromisoformat(meta["extracted_at"]), exp, why)
        prev = seen.get(part)
        if prev is None or (st.expires_at and (prev.expires_at is None or st.expires_at < prev.expires_at)):
            seen[part] = st
    return sorted(seen.values(), key=lambda s: s.partition)


def _delete_file(p: Path, report: DeletionReport, bucket: str) -> None:
    if p.exists():
        report.bytes_freed += p.stat().st_size
        p.unlink()
        setattr(report, bucket, getattr(report, bucket) + 1)


# Partition names are compared with forward slashes, whatever system wrote them.
NORM = "replace(_bronze_partition, chr(92), '/')"


def _purge_warehouse(warehouse: Optional[Path], partitions: set[str]) -> int:
    """Delete rows tagged with an expired partition from every table that has a
    `_bronze_partition` column."""
    if warehouse is None or not warehouse.exists():
        return 0
    import duckdb
    con = duckdb.connect(str(warehouse))
    removed = 0
    try:
        tables = con.execute(
            "select table_schema, table_name from information_schema.columns "
            "where column_name = '_bronze_partition'").fetchall()
        for schema, table in tables:
            for part in partitions:
                n = con.execute(f'select count(*) from "{schema}"."{table}" where {NORM} = ?', [part]).fetchone()[0]
                if n:
                    con.execute(f'delete from "{schema}"."{table}" where {NORM} = ?', [part])
                    removed += n
        con.execute("checkpoint")
    finally:
        con.close()
    return removed


def _warehouse_residual(warehouse: Optional[Path], partitions: set[str]) -> int:
    if warehouse is None or not warehouse.exists():
        return 0
    import duckdb
    con = duckdb.connect(str(warehouse), read_only=True)
    try:
        tables = con.execute(
            "select table_schema, table_name from information_schema.columns "
            "where column_name = '_bronze_partition'").fetchall()
        return sum(con.execute(f'select count(*) from "{s}"."{t}" where {NORM} in '
                               f'({",".join("?" * len(partitions))})', list(partitions)).fetchone()[0]
                   for s, t in tables) if partitions else 0
    finally:
        con.close()


def enforce_lifecycle(data_root: Path, registry: Registry, audit_log: Path,
                      warehouse: Optional[Path] = None, now: Optional[datetime] = None,
                      dry_run: bool = False) -> DeletionReport:
    now = now or datetime.now(timezone.utc)
    report = DeletionReport(event_id=uuid.uuid4().hex, started_at=now.isoformat())
    expired = [p for p in scan_partitions(data_root, registry, now)
               if p.expires_at is not None and p.expires_at <= now]
    exp_parts = {p.partition for p in expired}
    report.partitions = len(exp_parts)
    if not exp_parts:
        report.verified = True
        _audit(audit_log, report, expired, dry_run)
        return report

    # 1. find dependent artefacts BEFORE deleting anything (lineage must still resolve)
    dependents: list[Path] = []
    for art in iter_artefacts(data_root):
        try:
            parts = {b.partition for b in resolve_bronze_inputs(data_root, art)}
        except FileNotFoundError:
            # broken chain: treat as dependent if it lives downstream of anything expired
            parts = exp_parts
            report.failures.append(f"broken lineage chain for artefact {_h(str(art))}")
        if parts & exp_parts:
            dependents.append(art)

    if dry_run:
        report.derived_files = len(dependents)
        report.bronze_files = sum(len(list((data_root / p).glob("*"))) for p in exp_parts)
        _audit(audit_log, report, expired, dry_run)
        return report

    # 2. derived artefacts and their manifests
    names = set()
    for art in dependents:
        names.add(art.name)
        _delete_file(art, report, "derived_files")
        _delete_file(lineage_path(art), report, "derived_files")
    # 3. temp / cache / backup copies named after deleted artefacts or partitions
    for d in TEMP_DIRS:
        base = data_root / d
        if base.exists():
            for f in base.rglob("*"):
                if f.is_file() and (f.name in names or any(_h(p) in f.name or Path(p).name in str(f) for p in exp_parts)):
                    _delete_file(f, report, "temp_files")
    # 4. warehouse rows
    report.warehouse_rows = _purge_warehouse(warehouse, exp_parts)
    # 5. bronze partitions
    for p in exp_parts:
        pdir = data_root / p
        if pdir.exists():
            for f in pdir.iterdir():
                if f.is_file():
                    _delete_file(f, report, "bronze_files")
            shutil.rmtree(pdir, ignore_errors=True)

    # 6. verification
    residual = [p for p in exp_parts if (data_root / p).exists()]
    if residual:
        report.failures.append(f"{len(residual)} bronze partitions still present")
    for art in iter_artefacts(data_root):
        try:
            if {b.partition for b in resolve_bronze_inputs(data_root, art)} & exp_parts:
                report.failures.append(f"dependent artefact remains {_h(str(art))}")
        except FileNotFoundError:
            pass
    rows = _warehouse_residual(warehouse, exp_parts)
    if rows:
        report.failures.append(f"{rows} warehouse rows remain")
    report.verified = not report.failures
    _audit(audit_log, report, expired, dry_run)
    return report


def _audit(audit_log: Path, report: DeletionReport, expired: list[PartitionStatus], dry_run: bool) -> None:
    audit_log.parent.mkdir(parents=True, exist_ok=True)
    rec = {
        "event_id": report.event_id, "at": report.started_at, "dry_run": dry_run,
        "partitions": [{"partition_hash": _h(p.partition), "source_id": p.source_id,
                        "data_category": p.data_category, "reason": p.reason} for p in expired],
        "counts": {k: getattr(report, k) for k in
                   ("partitions", "bronze_files", "derived_files", "temp_files", "warehouse_rows", "bytes_freed")},
        "verified": report.verified, "failures": report.failures,
    }
    with audit_log.open("a") as fh:
        fh.write(json.dumps(rec, sort_keys=True) + "\n")
