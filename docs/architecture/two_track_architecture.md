# Two-track architecture

```
                 ┌──────────────────────── TRACK A (mandatory) ────────────────────────┐
 Wikimedia AQS ─┐│                                                                       │
 Wikipedia REST ├┼─► ingest (policy check) ─► Bronze ─► Silver ─► Gold ─► export guard ─┼─► GitHub Pages
 Wikidata ──────┤│        raw + .meta.json    dbt      star      lineage +   │
 TVmaze ────────┤│        extract_date=…              schema    attribution │
 IMDb (internal)┘│                                                            │
                 └────────────────────────────────────────────────────────────┼──────────┘
                                                                              │ public_export
                 ┌──────────────────────── TRACK B (conditional) ─────────────┼──────────┐
 YouTube API ────┼─► decision: require_permission ──X  (blocked until approvals.yaml     │
 Google Trends ──┼─► decision: require_permission ──X   records written evidence)        │
                 │   YouTube metadata probe (default terms, 30-day expiry) ─► Bronze     │
                 └───────────────────────────────────────────────────────────────────────┘
          Compliance Engine: policy registry + decision layer + lifecycle DAG + export guard
```

## Rules

1. **Isolation.** Track A dbt models live under `dbt/models/{staging,silver,gold}`. Track B models will live under `dbt/models/track_b/` and be disabled unless `var('track_b_enabled')` is true. A test (`tests/unit/test_track_isolation.py`) fails if any Track A model references a Track B model or a YouTube source.
2. **Permission gate.** Every connector calls `compliance.decision.enforce(registry, source, category, "ingest")` before its first request. Track B connectors therefore stop with `PolicyViolation` until approvals exist.
3. **Default terms probe.** The only YouTube activity allowed now is a metadata/statistics probe (channel registry, batching test, comment-availability status) under default terms. Its Bronze partitions carry `expires_at = extracted_at + 30 days`; nothing from it is aggregated, derived or exported.
4. **Separate research claims.** Track A answers OD-RQ1 to OD-RQ5. Track B answers RQ1 to RQ8. The website labels which track a finding belongs to.
5. **Completion.** The project is complete at the end of Phase 4 using Track A alone.
