"""Run-level operational metadata (fact_pipeline_execution source).

Each task appends one JSON line to data/ops/runs.jsonl. Only our own
operational facts are recorded: no payloads, no restricted identifiers.
"""
from __future__ import annotations

import json
import time
import traceback
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


@contextmanager
def record_run(data_root: Path, dag_id: str, task_id: str, run_id: str | None = None):
    rec = {"execution_id": uuid.uuid4().hex, "dag_id": dag_id, "task_id": task_id,
           "run_id": run_id or uuid.uuid4().hex[:12],
           "started_at": datetime.now(timezone.utc).isoformat(), "status": "running",
           "records_in": 0, "records_out": 0, "records_rejected": 0, "http_requests": 0,
           "http_retries": 0, "error_class": None}
    t0 = time.monotonic()
    try:
        yield rec
        rec["status"] = "success"
    except Exception as exc:
        rec["status"] = "failed"
        rec["error_class"] = type(exc).__name__
        rec["error_summary"] = traceback.format_exception_only(type(exc), exc)[-1].strip()[:300]
        raise
    except BaseException as exc:  # killed (KeyboardInterrupt, SystemExit): record it as interrupted
        rec["status"] = "interrupted"
        rec["error_class"] = type(exc).__name__
        raise
    finally:
        rec["ended_at"] = datetime.now(timezone.utc).isoformat()
        rec["duration_s"] = round(time.monotonic() - t0, 3)
        out = data_root / "ops" / "runs.jsonl"
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("a") as fh:
            fh.write(json.dumps(rec, sort_keys=True, default=str) + "\n")
