# ADR-0002: Remove MinIO

- **Status:** Accepted
- **Date:** 2026-12-03
- **Deciders:** Nahian Ibnat

## Context
MinIO was proposed as object storage. Measured volumes do not need an object store, and running it adds a container, credentials and a failure mode.

## Decision
Use the local filesystem for Bronze/Silver/Gold Parquet and JSON.

## Consequences
One fewer service. Migration path documented in ADR-0001.
