# ADR-0008: Partition Bronze by extraction date

- **Status:** Accepted
- **Date:** 2026-12-03
- **Deciders:** Nahian Ibnat

## Context
Sources with retention limits (YouTube: 30 days) need whole-partition deletion; 'immutable raw storage' cannot override that.

## Decision
Bronze path: `bronze/<source>/<dataset>/extract_date=YYYY-MM-DD/`. Each payload has a `.meta.json` sidecar with checksum, run id, policy version and `expires_at`. Derived files record their input partitions in a lineage manifest so deletion can cascade.

## Consequences
Deletion is a partition drop plus a lineage-driven cascade, which is testable with synthetic fixtures.
