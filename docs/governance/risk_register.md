# Risk register v2 (2026-12-03)

L = likelihood, I = impact (Low / Med / High). Owner is Nahian Ibnat unless stated. Status: Open, Mitigating, Closed, Realised.

| ID | Risk | Track | L | I | Mitigation | Trigger / indicator | Status |
|---|---|---|---|---|---|---|---|
| R01 | Researcher Program application refused, delayed or not eligible | B | Med | Med | Track A independent of Track B (ADR-0006); Derived Metrics amendment as fallback | No response within 8 weeks of submission | Open |
| R02 | Eligibility through CEU unclear (appointment type, end date, institution list) | B | Med | Med | Verify with CEU before any submission; no claims in draft | CEU answer | Open |
| R03 | Animated content has comments off (made for kids) | B | High | Med | Comment-availability audit; H5 suspended unless coverage is adequate | Audit result | Open |
| R04 | Cross-owner restriction blocks the comparison group | B | High | Med | Comparison only under research permission; Track A comparison uses Wikimedia | Permission scope | Open |
| R05 | Wikimedia rate limiting slows ingestion | A | **Realised** | Med | Sequential client, Retry-After backoff, monthly grain first, incremental fetch of new months only | Pilot: 40% of first attempts got 429; 32.7 s per successful request | Mitigating |
| R06 | Wikidata and TVmaze unreachable from the cloud build sandbox | A | **Realised** | Low | Connectors run on the local machine; offline parser tests use labelled synthetic fixtures; TVmaze episode list read via a separate web-fetch tool and marked for replacement | 403 from sandbox egress proxy | Mitigating |
| R07 | Article renames, redirects and missing editions bias attention measures | A | **Realised** | High | Resolve canonical titles via REST summary; track redirects; report sitelink coverage (OD-RQ5) | Pilot: 2 English series truncated; 1 seed title was a redirect | Mitigating |
| R08 | Wikipedia language editions misread as countries | A | Med | High | Fixed wording rules on site and in reports; no maps from editions | Review checklist | Open |
| R09 | Pageviews misread as people | A | Med | Med | Label as "requests"; user agent only | Review checklist | Open |
| R10 | Comparison corpus picked by convenience | A | Med | High | Selection criteria written before querying (corpus_selection.md); selection log kept | Any entity added without a log entry | Open |
| R11 | Verbal / non-verbal and audience coding is subjective; single coder (amendment 3) | A/B | High | Med | Blind, randomised sheet; evidence quote per code; exclusions with reasons; limitation stated with every corpus-based result | No reliability statistic possible | Accepted |
| R12 | WDQS backend migration breaks queries | A | Med | Low | Endpoint in config; contract test | Query failures | Open |
| R13 | Airflow on Windows unstable or memory-heavy | A | Med | Med | Docker Desktop + WSL 2; pipeline logic runnable without Airflow | Container restarts | Open |
| R14 | Restricted data leaks into public export | A/B | Low | High | Export guard + CI test on every push + synthetic-fixture tests | Guard failure | Mitigating |
| R15 | Deletion incomplete (caches, temp files, derived outputs) | B | Med | High | Lineage-driven cascade; deletion verification step; content-free audit | Residual files after cascade | Mitigating |
| R16 | Wikipedia text licence terms not yet reviewed | A | Med | Low | `public_export: require_review` until reviewed | Review recorded | Open |
| R17 | IMDb permission withdrawn | A | Low | Low | TVmaze/Wikidata cover the same episode metadata | IMDb notice | Open |
| R18 | Scope exceeds available time | A/B | High | High | Gate-based roadmap; Phase 4 is a complete endpoint | Phase slips > 4 weeks | Open |
| R19 | Franchise objection to name or visuals | A | Low | Med | Disclaimer; original drawings only; no franchise assets | Takedown request | Open |
| R20 | Pilot coverage findings generalise poorly to full corpus | A | Med | Med | Phase 2 re-measures coverage on the selected corpus | Large coverage change | Open |

Changes from v1: added R02, R05 (realised), R06 (realised), R07 to R12, R14 to R16, R20. Lowered R01 impact from High to Med because Track A no longer depends on it.
