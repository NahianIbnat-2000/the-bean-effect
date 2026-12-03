"""Bronze-layer writer: raw payload + provenance sidecar.

Layout::

    data/bronze/<source_id>/<dataset>/extract_date=YYYY-MM-DD/<key>.json
    data/bronze/<source_id>/<dataset>/extract_date=YYYY-MM-DD/<key>.meta.json

Partitioning by extraction date lets the Compliance Engine expire whole
partitions for sources with retention limits. Writes are idempotent: the same
key and checksum on the same date is a no-op.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Optional

SCHEMA_VERSION = "bronze.v1"
_SAFE = re.compile(r"[^A-Za-z0-9._=-]+")


def _replace_with_retry(src: Path, dst: Path, attempts: int = 12, base_delay_s: float = 0.01) -> None:
    """os.replace, retried on PermissionError.

    On Windows, replacing a file fails with 'Access is denied' while another
    thread or process has the target open or is replacing it at the same moment.
    Linux never raises here. Retrying with short exponential backoff (about 40 s
    worst case) resolves the transient lock; a persistent lock still raises."""
    for i in range(attempts):
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if i == attempts - 1:
                raise
            time.sleep(min(base_delay_s * (2 ** i), 10.0))


def safe_key(*parts: str) -> str:
    """File-system-safe key that stays readable and is stable across runs."""
    raw = "__".join(parts)
    cleaned = _SAFE.sub("_", raw)[:150]
    digest = hashlib.sha1(raw.encode("utf-8")).hexdigest()[:10]
    return f"{cleaned}__{digest}"


@dataclass
class BronzeWrite:
    path: Path
    meta_path: Path
    sha256: str
    written: bool  # False when an identical payload already existed


def write_bronze(
    root: Path,
    source_id: str,
    dataset: str,
    key: str,
    payload: bytes,
    request_url: str,
    http_status: int,
    run_id: str,
    policy_version: str,
    extract_date: Optional[date] = None,
    expires_at: Optional[str] = None,
    extra: Optional[dict[str, Any]] = None,
) -> BronzeWrite:
    extract_date = extract_date or datetime.now(timezone.utc).date()
    part = root / "bronze" / source_id / dataset / f"extract_date={extract_date.isoformat()}"
    part.mkdir(parents=True, exist_ok=True)
    path = part / f"{key}.json"
    meta_path = part / f"{key}.meta.json"
    sha = hashlib.sha256(payload).hexdigest()

    if path.exists() and meta_path.exists():
        try:
            existing = json.loads(meta_path.read_text())
        except (PermissionError, json.JSONDecodeError):
            existing = {}  # being replaced right now; fall through and write
        if existing.get("sha256") == sha:
            return BronzeWrite(path, meta_path, sha, written=False)

    # Unique temp name per writer: two concurrent runs writing the same key must
    # never share a temp file (Phase 1 incident, 2026-12-03). os.replace is atomic,
    # so the last writer wins and readers never see a half-written file.
    tmp = path.with_name(f"{path.name}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp")
    try:
        tmp.write_bytes(payload)
        _replace_with_retry(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()
    meta = {
        "schema_version": SCHEMA_VERSION,
        "source_id": source_id,
        "dataset": dataset,
        "key": key,
        "request_url": request_url,
        "http_status": http_status,
        "sha256": sha,
        "bytes": len(payload),
        "extracted_at": datetime.now(timezone.utc).isoformat(),
        "extract_date": extract_date.isoformat(),
        "run_id": run_id,
        "policy_version": policy_version,
        "expires_at": expires_at,
    }
    if extra:
        meta.update(extra)
    mtmp = meta_path.with_name(f"{meta_path.name}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp")
    try:
        mtmp.write_text(json.dumps(meta, indent=2, sort_keys=True))
        _replace_with_retry(mtmp, meta_path)
    finally:
        if mtmp.exists():
            mtmp.unlink()
    return BronzeWrite(path, meta_path, sha, written=True)
