# Comparison corpus: selection methodology (written before querying)

Status: **Protocol v1, fixed 2026-12-03, before any Wikidata selection query was run.** Changes after this date need a dated amendment below, with a reason.

## Purpose

Select entertainment entities for OD-RQ1 to OD-RQ5 (Wikimedia attention) by rules, not convenience. The corpus supports description and comparison. It does not support causal claims: groups differ in age, genre, distribution, audience, runtime and availability, and shared casting (Mr. Bean and Blackadder) does not create a controlled comparison.

## Unit

A television series entity in Wikidata (one QID). Films, specials and franchises as a whole are recorded as related entities but are not corpus units, except where noted.

## Inclusion criteria (all required)

1. **Type:** instance of (P31) television series or a subclass (class QIDs resolved, recorded and checked against labels at query time), including animated series.
2. **Genre:** genre (P136) includes comedy or a subclass (e.g. sitcom, sketch comedy, comedy-drama is excluded).
3. **Period:** first broadcast (P580 or P577) between 1970-01-01 and 2015-12-31, so every unit is at least 10 years old by 2026 and pageview data (from 2015-07) cover its post-release life consistently.
4. **Coverage floor:** an English Wikipedia article exists, plus articles in at least 5 Wikipedia language editions (sitelinks). The floor keeps the edition-share measures defined; its effect is reported (OD-RQ5).
5. **Origin:** for the *British* stratum, country of origin (P495) includes the United Kingdom. The *non-verbal* stratum has no origin restriction.
6. **Dialogue coding:** the unit can be coded as predominantly non-verbal or dialogue-driven under the protocol below with cited evidence. Uncodable units are excluded and logged.

## Strata

| Stratum | Rule | Purpose |
|---|---|---|
| S1 Atkinson | Lead cast (P161) includes Rowan Atkinson (QID resolved and recorded at query time) | Same lead performer; not a control |
| S2 British dialogue-driven | UK origin, coded dialogue-driven, top *k* by sitelinks | Verbal reference group |
| S3 Non-verbal | Coded predominantly non-verbal, any origin, top *k* by sitelinks | Non-verbal reference group |
| S4 Animated | Animated (P31 animated series or genre animation) within S2/S3 | Live-action vs animated contrast |

*k* = 10 per stratum, fixed here. Ranking by sitelinks is a transparent, reproducible popularity proxy; it also builds in selection on popularity, which is reported as a limitation.

## Dialogue coding protocol

- **Predominantly non-verbal:** the main characters do not speak intelligible dialogue in a natural language for most of their screen time (mime, gibberish, sound effects, music), per a cited source (Wikipedia article text, Wikidata description, production company material).
- **Dialogue-driven:** jokes depend mainly on spoken dialogue, per a cited source.
- Each code stores: entity QID, code, source URL, quoted evidence (≤ 25 words), coder, date.
- Two human coders code independently; disagreements are resolved by discussion and logged; percent agreement and Cohen's kappa are reported. Machine-suggested codes may be shown to coders only after their independent code is recorded, and are never reported as ground truth.

## Exclusions

Films; talk/panel shows; stand-up specials; children's educational programmes without comedy genre; entities with fewer than 5 sitelinks; entities whose English article is a disambiguation page.

## Selection log

`research/corpus/selection_log.csv`: query hash, query date, QID, label, each criterion pass/fail, stratum, decision, reason. The Phase 1 seed list (`configs/corpus_seed.yaml`) is **not** the corpus; it was used only to test connectors and measure coverage.

## Amendments

_None yet._
