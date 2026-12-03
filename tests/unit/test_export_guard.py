"""The website export must reject anything restricted. Synthetic fixtures only."""
import json
from pathlib import Path

import polars as pl

from compliance.export_guard import validate_export, write_attribution
from compliance.lineage import BronzeInput, write_lineage
from tests.conftest import SECRET, make_bronze


def _open_export(data_root: Path, registry):
    b = make_bronze(data_root, "wikimedia_pageviews", "pageviews", "k", {"items": []})
    part = str(b.path.parent.relative_to(data_root))
    exp = data_root / "exports" / "v1"
    exp.mkdir(parents=True)
    f = exp / "attention.json"
    f.write_text(json.dumps({"rows": [{"lang": "en", "views": 10}]}))
    write_lineage(data_root, f, "t", [BronzeInput("wikimedia_pageviews", "pageviews", part)])
    write_attribution(exp, registry, {("wikimedia_pageviews", "pageviews")})
    return exp


def test_open_data_export_passes(data_root, registry):
    exp = _open_export(data_root, registry)
    res = validate_export(data_root, exp, registry)
    assert res.ok, res.violations


def test_restricted_lineage_is_rejected(data_root, registry):
    exp = _open_export(data_root, registry)
    r = make_bronze(data_root, "synthetic", "restricted_fixture", "s", {"text": SECRET})
    f = exp / "leak.json"
    f.write_text(json.dumps({"n": 1}))  # content looks harmless; lineage is not
    write_lineage(data_root, f, "t", [BronzeInput("synthetic", "restricted_fixture",
                                                   str(r.path.parent.relative_to(data_root)))])
    res = validate_export(data_root, exp, registry)
    assert not res.ok and any("restricted_fixture public_export=block" in v for v in res.violations)


def test_indirect_restricted_lineage_is_rejected(data_root, registry):
    exp = _open_export(data_root, registry)
    r = make_bronze(data_root, "imdb", "ratings", "r", {"x": 1})
    mid = data_root / "gold" / "joined.parquet"
    mid.parent.mkdir(parents=True)
    pl.DataFrame({"n": [1]}).write_parquet(mid)
    write_lineage(data_root, mid, "t", [BronzeInput("imdb", "ratings", str(r.path.parent.relative_to(data_root)))])
    f = exp / "derived.parquet"
    pl.DataFrame({"n": [1]}).write_parquet(f)
    write_lineage(data_root, f, "t", derived_inputs=[mid])
    res = validate_export(data_root, exp, registry)
    assert not res.ok and any("imdb.ratings" in v for v in res.violations)


def test_missing_lineage_is_rejected(data_root, registry):
    exp = _open_export(data_root, registry)
    (exp / "orphan.csv").write_text("a,b\n1,2\n")
    res = validate_export(data_root, exp, registry)
    assert not res.ok and any("missing lineage" in v for v in res.violations)


def test_forbidden_field_is_rejected_even_with_open_lineage(data_root, registry):
    exp = _open_export(data_root, registry)
    f = exp / "attention.json"
    f.write_text(json.dumps({"rows": [{"textDisplay": SECRET}]}))
    res = validate_export(data_root, exp, registry)
    assert not res.ok and any("forbidden fields" in v for v in res.violations)


def test_missing_attribution_is_rejected(data_root, registry):
    b = make_bronze(data_root, "tvmaze", "episodes", "e", {"x": 1})
    exp = data_root / "exports" / "v2"
    exp.mkdir(parents=True)
    f = exp / "episodes.json"
    f.write_text(json.dumps([{"name": "x"}]))
    write_lineage(data_root, f, "t", [BronzeInput("tvmaze", "episodes", str(b.path.parent.relative_to(data_root)))])
    res = validate_export(data_root, exp, registry)
    assert not res.ok and any("attribution" in v for v in res.violations)
    write_attribution(exp, registry, {("tvmaze", "episodes")})
    assert validate_export(data_root, exp, registry).ok


def test_empty_export_is_rejected(data_root, registry):
    exp = data_root / "exports" / "empty"
    exp.mkdir(parents=True)
    assert not validate_export(data_root, exp, registry).ok
