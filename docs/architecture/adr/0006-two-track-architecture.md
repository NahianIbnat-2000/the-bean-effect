# ADR-0006: Two independent implementation tracks

- **Status:** Accepted
- **Date:** 2026-12-03
- **Deciders:** Nahian Ibnat

## Context
Phase 0 showed the research core (YouTube comments, cross-owner comparison, derived metrics) depends on permissions the project does not hold.

## Decision
Track A (open data: Wikimedia, Wikidata, TVmaze, internal IMDb) is the mandatory core and must be complete at the end of Phase 4. Track B (YouTube research, Trends) is conditional and lives behind permission checks in the Compliance Engine. No Track A model may `ref()` a Track B model; a CI test enforces this.

## Consequences
The project is useful without approval. Track B code can exist but cannot run its restricted steps until `configs/approvals.yaml` records written evidence.
