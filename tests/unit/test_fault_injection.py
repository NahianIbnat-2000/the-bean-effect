"""Phase 3, criteria B1-B5: failure recovery under injected faults.

Everything here runs offline on SYNTHETIC copies of one real CC0 payload
(tests/fixtures/real); the only change to each copy is the article name.
See docs/governance/phase3_acceptance_criteria.md.
"""
import json
import random
import subprocess
import sys
import textwrap
import time
from datetime import date
from pathlib import Path

import duckdb
import polars as pl
import pytest

from ingestion.common.http import FetchResult, PoliteClient
from ingestion.wikimedia.connector import WikimediaConnector
from pipelines.wikimedia_incremental import Target, load_checkpoint, run
from transformations.bronze_to_staging import build_staging

TODAY = date(2026, 12, 3)
ARTICLES = [f"Series {i}" for i in range(8)]
TARGETS = [Target("en.wikipedia", a) for a in ARTICLES]


def payload_for(real: bytes, article: str) -> bytes:
    d = json.loads(real)
    for it in d["items"]:
        it["article"] = article.replace(" ", "_")
    return json.dumps(d).encode()


class Connector:
    """Serves a distinct payload per article; can be told to fail or to die."""

    def __init__(self, real, die_after=None, fail=()):
        self.real, self.die_after, self.fail, self.calls = real, die_after, set(fail), []

    def fetch_pageviews(self, project, article, start, end, granularity):
        if self.die_after is not None and len(self.calls) == self.die_after:
            raise KeyboardInterrupt("simulated kill")
        self.calls.append(article)
        if article in self.fail:
            return FetchResult(url="u", status=503, body=None, records=[])
        return FetchResult(url=f"https://x.invalid/{article}", status=200, body=payload_for(self.real, article), records=[])


def staged_rows(data_root: Path) -> set:
    """Rows as Silver sees them: latest extraction per (project, article, month)."""
    files = list((data_root / "staging" / "wikimedia_pageviews" / "pageviews").glob("*.parquet"))
    df = pl.concat([pl.read_parquet(f) for f in files])
    df = df.sort("_extracted_at").group_by(["project", "article", "period_start"]).last()
    return set(df.select(["project", "article", "period_start", "views"]).iter_rows())


def runs(data_root: Path) -> list[dict]:
    return [json.loads(x) for x in (data_root / "ops" / "runs.jsonl").read_text().splitlines()]


# ---------------------------------------------------------------- B1
def test_b1_killed_run_resumes_without_duplicates_or_gaps(tmp_path, registry, real_pageviews_payload):
    clean, killed = tmp_path / "clean", tmp_path / "killed"
    run(clean, registry, Connector(real_pageviews_payload), TARGETS, today=TODAY)
    build_staging(clean, registry, "clean")

    with pytest.raises(KeyboardInterrupt):
        run(killed, registry, Connector(real_pageviews_payload, die_after=3), TARGETS, today=TODAY)
    assert runs(killed)[-1]["status"] == "interrupted"  # E1: the kill is on record
    second = Connector(real_pageviews_payload)
    run(killed, registry, second, TARGETS, today=TODAY)
    assert second.calls == ARTICLES[3:]  # resumes: the 3 saved series are not refetched
    run(killed, registry, Connector(real_pageviews_payload), TARGETS, today=TODAY)  # and once more: no-op
    build_staging(killed, registry, "killed")

    assert staged_rows(killed) == staged_rows(clean)
    assert len(staged_rows(clean)) == len(ARTICLES) * 137


# ---------------------------------------------------------------- B2
class FlakySession:
    """requests.Session stand-in: 30% of responses are 429 or 503."""

    def __init__(self, real, seed=11, rate=0.30):
        self.real, self.rng, self.rate, self.headers, self.injected = real, random.Random(seed), rate, {}, 0

    def get(self, url, params=None, timeout=None):
        class R:
            pass
        r = R()
        r.url, r.headers = url, {}
        if self.rng.random() < self.rate:
            self.injected += 1
            r.status_code, r.content = self.rng.choice([429, 503]), b"{}"
            r.headers = {"Retry-After": "0"}
        else:
            article = url.split("/user/")[1].split("/monthly")[0]
            r.status_code, r.content = 200, payload_for(self.real, article.replace("_", " "))
        return r


def test_b2_thirty_percent_transient_errors_are_absorbed(data_root, registry, real_pageviews_payload):
    targets = [Target("en.wikipedia", f"Show {i}") for i in range(40)]
    sess = FlakySession(real_pageviews_payload)
    client = PoliteClient(session=sess, sleep=lambda s: None, min_interval_s=0, max_attempts=6)
    stats = run(data_root, registry, WikimediaConnector(client), targets, today=TODAY)
    assert stats["failed"] == 0 and stats["requests"] == 40
    assert len(load_checkpoint(data_root)) == 40
    rec = runs(data_root)[-1]
    assert sess.injected > 0 and rec["http_retries"] == sess.injected
    assert rec["http_requests"] == 40 + sess.injected


# ---------------------------------------------------------------- B3
def test_b3_corrupt_bronze_is_quarantined_not_fatal(data_root, registry, real_pageviews_payload):
    run(data_root, registry, Connector(real_pageviews_payload), TARGETS[:3], today=TODAY)
    metas = sorted((data_root / "bronze").rglob("*.meta.json"))
    # truncated payload (as after a crash mid-copy) and a garbled sidecar
    p0 = metas[0].with_name(metas[0].name.replace(".meta.json", ".json"))
    p0.write_bytes(p0.read_bytes()[:500])
    metas[1].write_text("{not json")

    counts = build_staging(data_root, registry, "r")
    assert counts["_quarantined"] == 2
    assert len({a for _, a, _, _ in staged_rows(data_root)}) == 1  # the intact series still staged
    log = [json.loads(x) for x in (data_root / "ops" / "quarantine.jsonl").read_text().splitlines()]
    assert len(log) == 2 and {("checksum" in r["reason"]) or ("sidecar" in r["reason"]) for r in log} == {True}
    assert len(list((data_root / "quarantine").rglob("*.json"))) >= 3  # moved, not deleted
    # ingestion does not crash on the gap either: it notices and refetches the lost series
    again = Connector(real_pageviews_payload)
    run(data_root, registry, again, TARGETS[:3], today=TODAY)
    assert len(again.calls) == 2


# ---------------------------------------------------------------- B4
HOLDER = textwrap.dedent("""
    import duckdb, sys, time
    con = duckdb.connect(sys.argv[1])
    print("ready", flush=True)
    time.sleep(float(sys.argv[2]))
""")


def _hold_lock(path: Path, seconds: float) -> subprocess.Popen:
    p = subprocess.Popen([sys.executable, "-c", HOLDER, str(path), str(seconds)], stdout=subprocess.PIPE, text=True)
    assert p.stdout.readline().strip() == "ready"
    return p


def test_b4_locked_warehouse_waits_then_succeeds_or_names_the_lock(tmp_path):
    from pipelines.tasks import connect_with_retry
    wh = tmp_path / "w.duckdb"
    duckdb.connect(str(wh)).close()
    holder = _hold_lock(wh, 1.5)
    t0 = time.monotonic()
    con = connect_with_retry(wh, read_only=True, attempts=30, delay_s=0.2)
    assert time.monotonic() - t0 > 0.5  # it had to wait
    con.close()
    holder.wait()

    holder = _hold_lock(wh, 5)
    with pytest.raises(RuntimeError, match="still locked by another process"):
        connect_with_retry(wh, read_only=True, attempts=2, delay_s=0.1)
    holder.kill()


def _export_env(tmp_path, monkeypatch):
    import pipelines.tasks as tasks
    data = tmp_path / "data"
    wh = data / "warehouse" / "w.duckdb"
    wh.parent.mkdir(parents=True)
    con = duckdb.connect(str(wh))
    con.execute("create schema gold; create schema silver")
    con.execute("create table gold.gold_attention_coverage as select 'en.wikipedia' project, 'X' article, "
                "10 months_observed, '2016-01-01' first_obs, '2025-12-01' last_obs, 100 total_views, 1.0 coverage_share")
    con.execute("create table silver.silver_pageviews_monthly as select "
                "'bronze/wikimedia_pageviews/pageviews/extract_date=2026-12-01' _bronze_partition")
    con.close()
    monkeypatch.setattr(tasks, "DATA", data)
    monkeypatch.setattr(tasks, "WAREHOUSE", wh)
    return tasks, data


def test_b4_export_is_atomic_on_success(tmp_path, monkeypatch):
    tasks, data = _export_env(tmp_path, monkeypatch)
    out = tasks.task_export_attention("run:1")
    final = Path(out["export_dir"])
    assert final.name == "run_1" and (final / "attention_coverage.json").exists()
    assert not list((data / "exports").glob(".tmp_*"))
    lineage = json.loads((final / "attention_coverage.json.lineage.json").read_text())
    assert lineage["artefact"].endswith("exports/run_1/attention_coverage.json")


def test_b4_rejected_export_never_appears_under_final_name(tmp_path, monkeypatch):
    tasks, data = _export_env(tmp_path, monkeypatch)
    from compliance.export_guard import ExportResult
    monkeypatch.setattr(tasks, "validate_export", lambda *a: ExportResult(ok=False, violations=["synthetic"]))
    with pytest.raises(RuntimeError, match="export rejected"):
        tasks.task_export_attention("run2")
    assert not (data / "exports" / "run2").exists()
    assert (data / "exports" / "_rejected" / "run2" / "attention_coverage.json").exists()
    assert not list((data / "exports").glob(".tmp_*"))


# ---------------------------------------------------------------- B5
def test_b5_retry_fetches_only_the_failed_targets(data_root, registry, real_pageviews_payload):
    with pytest.raises(RuntimeError, match="2 of 8 targets failed"):
        run(data_root, registry, Connector(real_pageviews_payload, fail={"Series 2", "Series 5"}), TARGETS, today=TODAY)
    assert runs(data_root)[-1]["status"] == "failed"
    retry = Connector(real_pageviews_payload)
    run(data_root, registry, retry, TARGETS, today=TODAY)
    assert retry.calls == ["Series 2", "Series 5"]
