# ADR-0007: Policy-aware Compliance Engine with default deny

- **Status:** Accepted
- **Date:** 2026-12-03
- **Deciders:** Nahian Ibnat

## Context
Source terms differ by source and data category (retention, publication, derived metrics). Documentation alone does not stop a mistaken export.

## Decision
A machine-readable registry (`configs/policy_registry.yaml`) and a decision function (`compliance.decision.evaluate`) gate ingestion, retention, aggregation, derivation and export. Unknown sources, categories or operations return BLOCK. The website export refuses any file whose lineage includes a category without `public_export: allow`.

## Consequences
Every new dataset needs a registry entry before it can run. The engine implements technical controls based on reviewed terms; it is not legal advice or certification.
