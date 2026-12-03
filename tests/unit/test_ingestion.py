import json
from datetime import date

import polars as pl
import pytest

from ingestion.common.bronze import write_bronze
from ingestion.common.http import PoliteClient
from ingestion.wikimedia.connector import (
    PAGEVIEWS_FIRST_DAY, article_slug, pageviews_url, parse_pageviews,
)
from transformations.bronze_to_staging import build_staging


class _Resp:
    def __init__(self, status, body=b"{}", headers=None, url="https://x.invalid"):
        self.status_code, self.content, self.headers, self.url = status, body, headers or {}, url


class _Session:
    def __init__(self, responses):
        self.responses, self.headers, self.calls = list(responses), {}, 0

    def get(self, url, params=None, timeout=None):
        self.calls += 1
        return self.responses.pop(0)


def test_client_retries_429_and_honours_retry_after():
    sleeps = []
    s = _Session([_Resp(429, headers={"Retry-After": "7"}), _Resp(200, b'{"ok":1}')])
    c = PoliteClient(session=s, sleep=sleeps.append, min_interval_s=0)
    res = c.get("https://x.invalid")
    assert res.ok and s.calls == 2 and 7.0 in sleeps
    assert [r.status for r in res.records] == [429, 200]


def test_client_gives_up_after_max_attempts():
    s = _Session([_Resp(503)] * 3)
    res = PoliteClient(session=s, sleep=lambda _: None, max_attempts=3, min_interval_s=0).get("https://x.invalid")
    assert res.status == 503 and not res.ok and len(res.records) == 3


def test_client_sends_user_agent():
    s = _Session([_Resp(200)])
    PoliteClient(session=s, sleep=lambda _: None)
    assert "TheBeanEffect" in s.headers["User-Agent"]


def test_pageviews_url_clamps_to_first_available_day():
    u = pageviews_url("en.wikipedia", "Mr. Bean", date(2010, 1, 1), date(2015, 12, 31), "daily")
    assert "/20150701/20151231" in u and "/Mr._Bean/" in u
    assert PAGEVIEWS_FIRST_DAY == date(2015, 7, 1)


def test_article_slug_encodes_unicode_and_punctuation():
    assert article_slug("Monty Python's Flying Circus") == "Monty_Python%27s_Flying_Circus"
    assert article_slug("Мистер Бин") == "%D0%9C%D0%B8%D1%81%D1%82%D0%B5%D1%80_%D0%91%D0%B8%D0%BD"


def test_parse_real_pageviews_fixture(real_pageviews_payload):
    rows = parse_pageviews(real_pageviews_payload)
    assert rows and rows[0].period_start == date(2015, 7, 1)
    assert all(r.views >= 0 for r in rows)
    assert len({r.period_start for r in rows}) == len(rows), "duplicate months in source"


def test_bronze_write_is_idempotent(data_root):
    kw = dict(request_url="u", http_status=200, run_id="r", policy_version="p", extract_date=date(2026, 12, 3))
    a = write_bronze(data_root, "wikimedia_pageviews", "pageviews", "k", b'{"items":[]}', **kw)
    b = write_bronze(data_root, "wikimedia_pageviews", "pageviews", "k", b'{"items":[]}', **kw)
    assert a.written and not b.written
    assert len(list(a.path.parent.glob("*"))) == 2


def test_staging_rebuild_is_idempotent(data_root, registry, real_pageviews_payload):
    write_bronze(data_root, "wikimedia_pageviews", "pageviews", "en_mrbean", real_pageviews_payload,
                 request_url="u", http_status=200, run_id="r", policy_version="p",
                 extract_date=date(2026, 12, 3))
    c1 = build_staging(data_root, registry, "run1")
    files1 = sorted((data_root / "staging").rglob("*.parquet"))
    c2 = build_staging(data_root, registry, "run2")
    files2 = sorted((data_root / "staging").rglob("*.parquet"))
    assert c1 == c2 and files1 == files2
    df = pl.read_parquet(files2[0])
    assert df.height == c1["wikimedia_pageviews.pageviews"]
    assert df.select(["project", "article", "period_start"]).is_duplicated().sum() == 0
    assert df["_bronze_partition"].null_count() == 0


def test_concurrent_bronze_writes_to_same_key_do_not_crash(data_root):
    """Regression test for the 2026-12-03 race: two DAG runs wrote the same key
    with a shared temp filename and one failed with FileNotFoundError."""
    import threading
    errors = []

    def writer(i):
        try:
            for _ in range(30):
                write_bronze(data_root, "wikimedia_pageviews", "pageviews", "same_key",
                             b'{"items":[]}' if i % 2 else b'{"items": []}', request_url="u",
                             http_status=200, run_id=f"r{i}", policy_version="p",
                             extract_date=date(2026, 12, 3))
        except Exception as exc:  # pragma: no cover - failure path
            errors.append(exc)

    threads = [threading.Thread(target=writer, args=(i,)) for i in range(6)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert not errors, errors
    part = data_root / "bronze" / "wikimedia_pageviews" / "pageviews" / "extract_date=2026-12-03"
    assert sorted(p.name for p in part.iterdir()) == ["same_key.json", "same_key.meta.json"]


def test_replace_retries_windows_style_permission_error(tmp_path, monkeypatch):
    """Simulates Windows: os.replace refuses while the target is busy, then succeeds."""
    import os as _os
    from ingestion.common import bronze
    calls = {"n": 0}
    real = _os.replace

    def flaky(src, dst):
        calls["n"] += 1
        if calls["n"] <= 3:
            raise PermissionError(13, "Access is denied")
        return real(src, dst)

    monkeypatch.setattr(bronze.os, "replace", flaky)
    src, dst = tmp_path / "a.tmp", tmp_path / "a.json"
    src.write_text("x")
    bronze._replace_with_retry(src, dst, base_delay_s=0)
    assert dst.read_text() == "x" and calls["n"] == 4


def test_replace_gives_up_on_persistent_lock(tmp_path, monkeypatch):
    from ingestion.common import bronze

    def always(src, dst):
        raise PermissionError(13, "Access is denied")

    monkeypatch.setattr(bronze.os, "replace", always)
    src = tmp_path / "a.tmp"
    src.write_text("x")
    with pytest.raises(PermissionError):
        bronze._replace_with_retry(src, tmp_path / "a.json", attempts=3, base_delay_s=0)
