"""E2: the reliability report is computed from run records only (SYNTHETIC records)."""
import json

from scripts.reliability_report import build, to_markdown


def test_report_counts_and_rates(tmp_path):
    ops = tmp_path / "ops"
    ops.mkdir()
    recs = [
        {"dag_id": "d", "task_id": "t", "run_id": "r1", "status": "success", "duration_s": 10, "http_requests": 100, "http_retries": 5, "records_out": 7, "started_at": "2026-12-01"},
        {"dag_id": "d", "task_id": "t", "run_id": "r2", "status": "failed", "duration_s": 30, "http_requests": 50, "http_retries": 10, "error_class": "RuntimeError", "started_at": "2026-12-02"},
        {"dag_id": "d", "task_id": "t", "run_id": "r3", "status": "interrupted", "duration_s": 2, "started_at": "2026-12-03"},
        {"dag_id": "d", "task_id": "t", "run_id": "r0", "status": "running", "started_at": "2026-11-30"},
        {"dag_id": "d", "task_id": "t", "run_id": "bench_1", "status": "success", "duration_s": 1},
    ]
    (ops / "runs.jsonl").write_text("\n".join(json.dumps(r) for r in recs) + "\nnot json\n")
    r = build(tmp_path)
    pipe = [t for t in r["tasks"] if t["kind"] == "pipeline"][0]
    assert (pipe["executions"], pipe["success"], pipe["failed"], pipe["interrupted"], pipe["never_closed"]) == (4, 1, 1, 1, 1)
    assert pipe["success_rate"] == round(1 / 3, 4) and pipe["retry_rate"] == 0.1 and pipe["duration_median_s"] == 10
    assert pipe["error_classes"] == {"RuntimeError": 1} and pipe["rows_out"] == 7
    assert [t for t in r["tasks"] if t["kind"] == "benchmark"][0]["executions"] == 1
    md = to_markdown(r)
    assert "33.3%" in md and "10.0%" in md
