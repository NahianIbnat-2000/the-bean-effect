"""Lifecycle tests on SYNTHETIC fixtures only (source id `synthetic`)."""
import json
from pathlib import Path

import duckdb
import polars as pl
import yaml

from compliance.lifecycle import enforce_lifecycle, scan_partitions
from compliance.lineage import BronzeInput, write_lineage
from compliance.registry import REGISTRY_PATH, load_registry
from tests.conftest import SECRET, make_bronze


def _build_world(data_root: Path, sep: str = "/"):
    # restricted synthetic data, 40 days old (policy max 30 days)
    r = make_bronze(data_root, "synthetic", "restricted_fixture", "item_a",
                    {"text": SECRET, "count": 3}, days_ago=40)
    # open data, also 40 days old (no retention limit)
    o = make_bronze(data_root, "wikimedia_pageviews", "pageviews", "open_a",
                    {"items": []}, days_ago=40)
    # sep="\\" stores names the way a Windows process wrote them before Phase 3
    r_part = r.path.parent.relative_to(data_root).as_posix().replace("/", sep)
    o_part = o.path.parent.relative_to(data_root).as_posix().replace("/", sep)

    silver = data_root / "silver" / "synthetic.parquet"
    silver.parent.mkdir(parents=True)
    pl.DataFrame({"count": [3], "_bronze_partition": [r_part]}).write_parquet(silver)
    write_lineage(data_root, silver, "t", [BronzeInput("synthetic", "restricted_fixture", r_part)])

    gold = data_root / "gold" / "mixed.parquet"
    gold.parent.mkdir(parents=True)
    pl.DataFrame({"n": [1]}).write_parquet(gold)
    write_lineage(data_root, gold, "t", [BronzeInput("wikimedia_pageviews", "pageviews", o_part)], [silver])

    open_gold = data_root / "gold" / "open_only.parquet"
    pl.DataFrame({"n": [2]}).write_parquet(open_gold)
    write_lineage(data_root, open_gold, "t", [BronzeInput("wikimedia_pageviews", "pageviews", o_part)])

    export = data_root / "exports" / "v1" / "mixed.json"
    export.parent.mkdir(parents=True)
    export.write_text(json.dumps({"n": 1}))
    write_lineage(data_root, export, "t", derived_inputs=[gold])

    for d in ("cache", "backups", "tmp"):
        (data_root / d).mkdir()
    (data_root / "cache" / "synthetic.parquet").write_bytes(silver.read_bytes())
    (data_root / "backups" / "mixed.parquet").write_bytes(gold.read_bytes())
    (data_root / "tmp" / f"{Path(r_part).name}.partial").write_text(SECRET)

    wh = data_root / "warehouse.duckdb"
    con = duckdb.connect(str(wh))
    con.execute("create table fact_x(n int, _bronze_partition varchar)")
    con.execute("insert into fact_x values (1, ?), (2, ?)", [r_part, o_part])
    con.close()
    return r_part, o_part, silver, gold, open_gold, export, wh


def test_expired_restricted_data_is_deleted_everywhere_and_verified(data_root, registry):
    r_part, o_part, silver, gold, open_gold, export, wh = _build_world(data_root)
    audit = data_root / "audit" / "deletions.jsonl"
    rep = enforce_lifecycle(data_root, registry, audit, warehouse=wh)

    assert rep.verified, rep.failures
    assert rep.partitions == 1
    assert not (data_root / r_part).exists()
    assert (data_root / o_part).exists(), "open data must not be deleted"
    for p in (silver, gold, export):
        assert not p.exists(), f"dependent artefact {p.name} survived"
    assert open_gold.exists()
    assert not (data_root / "cache" / "synthetic.parquet").exists()
    assert not (data_root / "backups" / "mixed.parquet").exists()
    assert not list((data_root / "tmp").iterdir())
    con = duckdb.connect(str(wh), read_only=True)
    assert con.execute("select count(*) from fact_x").fetchone()[0] == 1
    con.close()


def test_audit_log_contains_no_restricted_content(data_root, registry):
    r_part, *_ , wh = _build_world(data_root)
    audit = data_root / "audit" / "deletions.jsonl"
    enforce_lifecycle(data_root, registry, audit, warehouse=wh)
    text = audit.read_text()
    assert SECRET not in text
    assert r_part not in text  # paths are hashed
    rec = json.loads(text.splitlines()[-1])
    assert rec["counts"]["warehouse_rows"] == 1 and rec["verified"] is True


def test_rerun_is_idempotent(data_root, registry):
    *_, wh = _build_world(data_root)
    audit = data_root / "audit" / "deletions.jsonl"
    enforce_lifecycle(data_root, registry, audit, warehouse=wh)
    rep2 = enforce_lifecycle(data_root, registry, audit, warehouse=wh)
    assert rep2.partitions == 0 and rep2.verified


def test_fresh_restricted_data_is_kept(data_root, registry):
    make_bronze(data_root, "synthetic", "restricted_fixture", "fresh", {"text": SECRET}, days_ago=5)
    rep = enforce_lifecycle(data_root, registry, data_root / "a.jsonl")
    assert rep.partitions == 0


def test_dry_run_deletes_nothing(data_root, registry):
    r_part, *_ = _build_world(data_root)
    rep = enforce_lifecycle(data_root, registry, data_root / "a.jsonl", dry_run=True)
    assert rep.partitions == 1 and (data_root / r_part).exists()


def test_permission_withdrawal_expires_data_immediately(data_root, tmp_path):
    make_bronze(data_root, "wikimedia_pageviews", "pageviews", "x", {"items": []}, days_ago=1)
    raw = yaml.safe_load(REGISTRY_PATH.read_text())
    ops = raw["sources"]["wikimedia_pageviews"]["data_categories"]["pageviews"]["operations"]
    ops["retain"] = "block"; ops["temp_store"] = "block"
    p = tmp_path / "reg.yaml"; p.write_text(yaml.safe_dump(raw))
    reg = load_registry(p, tmp_path / "none.yaml")
    st = scan_partitions(data_root, reg)
    assert st and st[0].expired and "not permitted" in st[0].reason


def test_windows_style_partition_names_are_still_deleted(data_root, registry):
    """Phase 3 regression: names written with backslashes on Windows must match
    the forward-slash names used everywhere else."""
    r_part, o_part, silver, gold, open_gold, export, wh = _build_world(data_root, sep="\\")
    rep = enforce_lifecycle(data_root, registry, data_root / "audit" / "d.jsonl", warehouse=wh)
    assert rep.verified, rep.failures
    assert not silver.exists() and not export.exists() and open_gold.exists()
    con = duckdb.connect(str(wh), read_only=True)
    assert con.execute("select count(*) from fact_x").fetchone()[0] == 1
