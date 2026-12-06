import json
from datetime import date

from ingestion.common.http import FetchResult
from pipelines.wikimedia_incremental import Target, last_complete_month, load_checkpoint, run


class FakeConnector:
    def __init__(self, payload):
        self.payload, self.calls = payload, []

    def fetch_pageviews(self, project, article, start, end, granularity):
        self.calls.append((project, article, start, end))
        return FetchResult(url=f"https://x.invalid/{article}/{start}", status=200, body=self.payload, records=[])


def test_last_complete_month():
    assert last_complete_month(date(2026, 12, 3)) == date(2026, 11, 1)
    assert last_complete_month(date(2027, 1, 15)) == date(2026, 12, 1)


def test_first_run_backfills_then_second_run_is_noop(data_root, registry, real_pageviews_payload):
    fc = FakeConnector(real_pageviews_payload)
    t = [Target("en.wikipedia", "Mr. Bean")]
    s1 = run(data_root, registry, fc, t, today=date(2026, 12, 3))
    assert s1["requests"] == 1 and fc.calls[0][2] == date(2015, 7, 1)
    s2 = run(data_root, registry, fc, t, today=date(2026, 12, 20))
    assert s2["requests"] == 0 and s2["skipped_up_to_date"] == 1
    assert len(list((data_root / "bronze").rglob("*.json"))) == 2  # payload + meta, no duplicates


def test_next_month_fetches_only_new_period(data_root, registry, real_pageviews_payload):
    fc = FakeConnector(real_pageviews_payload)
    t = [Target("en.wikipedia", "Mr. Bean")]
    run(data_root, registry, fc, t, today=date(2026, 12, 3))
    run(data_root, registry, fc, t, today=date(2027, 1, 5))
    assert fc.calls[-1][2] == date(2026, 12, 1) and fc.calls[-1][3] == date(2026, 12, 31)
    assert load_checkpoint(data_root)["en.wikipedia|Mr. Bean"]["last_month"] == "2026-12-01"


def test_run_log_written(data_root, registry, real_pageviews_payload):
    run(data_root, registry, FakeConnector(real_pageviews_payload), [Target("en.wikipedia", "X")], today=date(2026, 12, 3))
    rec = json.loads((data_root / "ops" / "runs.jsonl").read_text().splitlines()[-1])
    assert rec["status"] == "success" and rec["records_out"] > 0


def test_checkpoint_recovers_from_bronze(data_root, registry, real_pageviews_payload):
    from pipelines.wikimedia_incremental import rebuild_checkpoint_from_bronze
    fc = FakeConnector(real_pageviews_payload)
    run(data_root, registry, fc, [Target("en.wikipedia", "Mr. Bean")], today=date(2026, 12, 3))
    (data_root / "ops" / "checkpoints" / "wikimedia_pageviews.json").unlink()  # simulate loss
    cp = rebuild_checkpoint_from_bronze(data_root)
    assert cp["en.wikipedia|Mr. Bean"]["recovered_from_bronze"]
    s = run(data_root, registry, fc, [Target("en.wikipedia", "Mr. Bean")], today=date(2026, 12, 20))
    assert s["requests"] == 0


def test_stale_checkpoint_entry_is_dropped_and_series_refetched(data_root, registry, real_pageviews_payload):
    """Regression test: a checkpoint claiming data that Bronze does not hold must
    not cause a skip (Phase 1 incident, 2026-12-03)."""
    from pipelines.wikimedia_incremental import save_checkpoint
    save_checkpoint(data_root, {"en.wikipedia|Mr. Bean": {"last_month": "2026-11-01", "last_status": 200}})
    fc = FakeConnector(real_pageviews_payload)
    s = run(data_root, registry, fc, [Target("en.wikipedia", "Mr. Bean")], today=date(2026, 12, 3))
    assert s["checkpoint_entries_dropped"] == 1 and s["requests"] == 1


def test_valid_checkpoint_entry_is_kept(data_root, registry, real_pageviews_payload):
    fc = FakeConnector(real_pageviews_payload)
    t = [Target("en.wikipedia", "Mr. Bean")]
    run(data_root, registry, fc, t, today=date(2026, 12, 3))
    s = run(data_root, registry, fc, t, today=date(2026, 12, 20))
    assert s["checkpoint_entries_dropped"] == 0 and s["requests"] == 0


def test_partial_failure_fails_loudly_but_keeps_progress(data_root, registry, real_pageviews_payload):
    import pytest
    from ingestion.common.http import FetchResult

    class Flaky(FakeConnector):
        def fetch_pageviews(self, project, article, start, end, granularity):
            if article == "Bad":
                return FetchResult(url="u", status=429, body=None, records=[])
            return super().fetch_pageviews(project, article, start, end, granularity)

    with pytest.raises(RuntimeError, match="1 of 2 targets failed"):
        run(data_root, registry, Flaky(real_pageviews_payload),
            [Target("en.wikipedia", "Good"), Target("en.wikipedia", "Bad")], today=date(2026, 12, 3))
    assert load_checkpoint(data_root)["en.wikipedia|Good"]["last_month"] == "2026-11-01"


def _quiet_payload(real):
    """A series whose views stop in mid-2025 (SYNTHETIC: real payload truncated, article renamed)."""
    d = json.loads(real)
    d["items"] = [dict(i, article="Quiet") for i in d["items"] if i["timestamp"] < "2025070100"]
    return json.dumps(d).encode()


class UrlConnector(FakeConnector):
    """Returns the real request-URL shape, so Bronze records the months covered."""

    def fetch_pageviews(self, project, article, start, end, granularity):
        self.calls.append((project, article, start, end))
        if article == "Gone":
            return FetchResult(url="u", status=404, body=b"{}", records=[])
        url = (f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/{project}/all-access/user/"
               f"{article}/monthly/{start:%Y%m%d}/{end:%Y%m%d}")
        return FetchResult(url=url, status=200, body=self.payload, records=[])


def test_a2_series_without_recent_views_is_not_refetched(data_root, registry, real_pageviews_payload):
    """Phase 3 regression (A2, 2026-12-06): reconciliation compared the checkpoint with the
    last month that had views, so a quiet series was dropped and refetched every run."""
    t = [Target("en.wikipedia", "Quiet")]
    run(data_root, registry, UrlConnector(_quiet_payload(real_pageviews_payload)), t, today=date(2026, 12, 6))
    again = UrlConnector(_quiet_payload(real_pageviews_payload))
    s = run(data_root, registry, again, t, today=date(2026, 12, 6))
    assert again.calls == [] and s["checkpoint_entries_dropped"] == 0


def test_a2_title_without_any_pageviews_is_checked_once_per_month(data_root, registry, real_pageviews_payload):
    """Phase 3 regression (A2): a 404 (no pageviews for the title) was refetched in full every run."""
    t = [Target("en.wikipedia", "Gone")]
    run(data_root, registry, UrlConnector(real_pageviews_payload), t, today=date(2026, 12, 6))
    same_month = UrlConnector(real_pageviews_payload)
    run(data_root, registry, same_month, t, today=date(2026, 12, 20))
    assert same_month.calls == []
    next_month = UrlConnector(real_pageviews_payload)
    run(data_root, registry, next_month, t, today=date(2027, 1, 5))
    assert next_month.calls[0][2] == date(2026, 12, 1)  # only the new month
