# ADR-0001: Local-first architecture

- **Status:** Accepted (Phase 0 review, 2026-12-03)
- **Date:** 2026-12-03
- **Deciders:** Nahian Ibnat

## Context
Phase 0 sized the YouTube scenario at a few hundred MB and the open-data panel at a few million rows at most. Paid cloud services and distributed engines would add fixed cost and operating burden with no measurable benefit at this volume.

## Decision
All storage and compute run on the developer machine (Windows 11, Docker Desktop with WSL 2). Paths are kept S3-compatible in layout (`data/<layer>/<source>/<dataset>/<partition>`) so a later move to object storage only changes the root URI.

## Consequences
Zero infrastructure cost and simple reproducibility. Throughput is bounded by one machine; the benchmark lab must report hardware with every result. Revisit if any Silver table exceeds 50 GB or a full rebuild exceeds 2 hours.
