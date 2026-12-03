from datetime import datetime, timezone
from pathlib import Path

import pytest
import yaml

from compliance.decision import PolicyViolation, Verdict, enforce, evaluate
from compliance.registry import REGISTRY_PATH, load_registry


def test_registry_validates_and_every_category_is_complete(registry):
    cats = list(registry.iter_categories())
    assert len(cats) >= 10
    for c in cats:
        assert c.policy_url and c.policy_version and c.licence
        assert c.operations, f"{c.source_id}.{c.data_category} has no operations"


@pytest.mark.parametrize("src,cat,op", [
    ("nonexistent_source", "x", "ingest"),
    ("wikimedia_pageviews", "nonexistent_category", "ingest"),
    ("wikimedia_pageviews", "pageviews", "teleport"),
])
def test_unknown_defaults_to_block(registry, src, cat, op):
    assert evaluate(registry, src, cat, op).verdict is Verdict.BLOCK


def test_open_data_is_exportable(registry):
    assert evaluate(registry, "wikimedia_pageviews", "pageviews", "public_export").verdict is Verdict.ALLOW
    assert evaluate(registry, "tvmaze", "episodes", "public_export").permitted


def test_imdb_cannot_be_published(registry):
    for op in ("public_export", "redistribute"):
        assert evaluate(registry, "imdb", "ratings", op).verdict is Verdict.BLOCK
    assert evaluate(registry, "imdb", "title_metadata", "combine_cross_source").permitted


def test_unreviewed_wikipedia_text_requires_review(registry):
    assert evaluate(registry, "wikipedia_rest", "summary", "public_export").verdict is Verdict.REQUIRE_REVIEW


def test_youtube_default_terms(registry):
    now = datetime(2026, 12, 3, tzinfo=timezone.utc)
    d = evaluate(registry, "youtube_default", "statistics", "temp_store", now)
    assert d.verdict is Verdict.ALLOW_UNTIL and d.expires_at.startswith("2027-01-02")
    for op in ("retain", "derive_metric", "aggregate", "combine_cross_owner"):
        assert not evaluate(registry, "youtube_default", "statistics", op).permitted
    assert evaluate(registry, "youtube_default", "comments", "ingest").verdict is Verdict.REQUIRE_PERMISSION
    with pytest.raises(PolicyViolation):
        enforce(registry, "youtube_default", "comments", "ingest")


def test_trends_blocked_without_alpha_access(registry):
    assert evaluate(registry, "google_trends", "search_interest", "ingest").verdict is Verdict.REQUIRE_PERMISSION
    assert evaluate(registry, "google_trends", "search_interest", "public_export").verdict is Verdict.BLOCK


def test_granted_approval_requires_evidence(tmp_path):
    ap = tmp_path / "approvals.yaml"
    ap.write_text(yaml.safe_dump({"approvals": {"youtube_researcher_program": {"status": "granted", "evidence": None}}}))
    with pytest.raises(ValueError):
        load_registry(REGISTRY_PATH, ap)


def test_granted_approval_unlocks_only_listed_operations(tmp_path):
    ap = tmp_path / "approvals.yaml"
    ap.write_text(yaml.safe_dump({"approvals": {"youtube_researcher_program": {
        "status": "granted", "evidence": "docs/access/evidence/x.pdf"}}}))
    reg = load_registry(REGISTRY_PATH, ap)
    d = evaluate(reg, "youtube_default", "comments", "ingest")
    assert d.verdict is Verdict.ALLOW_UNTIL  # 30-day limit still applies
    # approval for comments does not unlock cross-owner combination or export
    assert evaluate(reg, "youtube_default", "comments", "combine_cross_owner").verdict is Verdict.BLOCK
    assert evaluate(reg, "youtube_default", "comments", "public_export").verdict is Verdict.BLOCK


def test_review_signoff_unlocks_review_gate(tmp_path):
    ap = tmp_path / "approvals.yaml"
    ap.write_text(yaml.safe_dump({"approvals": {}, "reviews": {
        "wikipedia_rest.summary.public_export": {"reviewer": "test", "date": "2026-12-03"}}}))
    reg = load_registry(REGISTRY_PATH, ap)
    assert evaluate(reg, "wikipedia_rest", "summary", "public_export").permitted
