"""Flatten Bronze JSON payloads into staging Parquet that dbt reads.

* One output file per Bronze partition and dataset, named deterministically,
  so re-running on the same Bronze input rewrites the same file (idempotent).
* Each row carries `_bronze_partition`, `_source_sha256` and `_run_id`, which the
  lifecycle manager uses for row-level deletion and the lineage explorer uses
  for provenance.
* Every output gets a lineage manifest pointing at its Bronze partition.
"""
from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import unquote

import polars as pl

from compliance.decision import enforce
from compliance.lineage import BronzeInput, write_lineage
from compliance.registry import Registry
from ingestion.wikimedia.connector import parse_aggregate, parse_langlinks, parse_pageviews, parse_summary

PARSERS = {
    ("wikimedia_pageviews", "pageviews"): "pageviews",
    ("wikimedia_pageviews", "aggregate"): "aggregate",
    ("wikipedia_rest", "summary"): "summary",
    ("wikipedia_rest", "langlinks"): "langlinks",
}


def _rows(dataset: str, payload: bytes, meta: dict) -> list[dict]:
    base = {"_bronze_partition": None, "_source_sha256": meta["sha256"], "_run_id": meta["run_id"],
            "_extracted_at": meta["extracted_at"], "_request_url": meta["request_url"]}
    if dataset == "pageviews":
        return [{**base, "project": r.project, "lang": r.project.split(".")[0], "article": r.article,
                 "granularity": r.granularity, "period_start": r.period_start, "access": r.access,
                 "agent": r.agent, "views": r.views} for r in parse_pageviews(payload)]
    if dataset == "aggregate":
        return [{**base, **r, "lang": r["project"].split(".")[0]} for r in parse_aggregate(payload)]
    if dataset == "summary":
        s = parse_summary(payload)
        s.pop("description", None)  # free text; not needed downstream
        req = unquote(meta["request_url"].split("/page/summary/")[1].split("?")[0]).replace("_", " ")
        return [{**base, **s, "requested_title": req}]
    if dataset == "langlinks":
        # the parent article is identified from the request URL
        parent = unquote(meta["request_url"].split("/page/")[1].split("/links/")[0]).replace("_", " ")
        src_lang = meta["request_url"].split("://")[1].split(".")[0]
        return [{**base, "src_lang": src_lang, "src_title_slug": parent, **ln} for ln in parse_langlinks(payload)]
    raise ValueError(dataset)


def build_staging(data_root: Path, registry: Registry, run_id: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    bronze = data_root / "bronze"
    for (source_id, dataset), kind in PARSERS.items():
        enforce(registry, source_id, dataset, "internal_process")
        ds_dir = bronze / source_id / dataset
        if not ds_dir.exists():
            continue
        for part in sorted(p for p in ds_dir.iterdir() if p.is_dir()):
            rows: list[dict] = []
            rel_part = str(part.relative_to(data_root))
            for meta_path in sorted(part.glob("*.meta.json")):
                meta = json.loads(meta_path.read_text())
                if meta.get("http_status") != 200:
                    continue
                payload = meta_path.with_name(meta_path.name.replace(".meta.json", ".json")).read_bytes()
                for r in _rows(kind, payload, meta):
                    r["_bronze_partition"] = rel_part
                    rows.append(r)
            if not rows:
                continue
            out_dir = data_root / "staging" / source_id / dataset
            out_dir.mkdir(parents=True, exist_ok=True)
            out = out_dir / f"{part.name}.parquet"
            df = pl.DataFrame(rows, infer_schema_length=None)
            sort_cols = [c for c in ("project", "article", "period_start", "title", "code") if c in df.columns]
            df.sort(sort_cols).write_parquet(out)
            write_lineage(data_root, out, run_id, [BronzeInput(source_id, dataset, rel_part)])
            counts[f"{source_id}.{dataset}"] = counts.get(f"{source_id}.{dataset}", 0) + df.height
    return counts
