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

_Superseded in part by amendment 3 (single coder; audience also coded)._

- **Predominantly non-verbal:** the main characters do not speak intelligible dialogue in a natural language for most of their screen time (mime, gibberish, sound effects, music), per a cited source (Wikipedia article text, Wikidata description, production company material).
- **Dialogue-driven:** jokes depend mainly on spoken dialogue, per a cited source.
- Each code stores: entity QID, code, source URL, quoted evidence (≤ 25 words), coder, date.
- Two human coders code independently; disagreements are resolved by discussion and logged; percent agreement and Cohen's kappa are reported. Machine-suggested codes may be shown to coders only after their independent code is recorded, and are never reported as ground truth.

## Exclusions

Films; talk/panel shows; stand-up specials; children's educational programmes without comedy genre; entities with fewer than 5 sitelinks; entities whose English article is a disambiguation page.

## Selection log

`research/corpus/selection_log.csv`: query hash, query date, QID, label, each criterion pass/fail, stratum, decision, reason. The Phase 1 seed list (`configs/corpus_seed.yaml`) is **not** the corpus; it was used only to test connectors and measure coverage.

## Amendments

### Amendment 1 (2026-12-03, before the first selection run)

Made after resolving identifiers (`research/corpus/id_candidates.csv`, query hash c48382e6e1f23c63) and before any selection query was run.

1. **Genre rule made explicit.** "Comedy or a subclass" is replaced by an explicit list of chosen genre IDs: comedy (Q40831), comedy television series (Q9335576), sitcom (Q170238), sketch comedy (Q743934), slapstick (Q624771, Q131994264). Reasons: the full subclass closure of comedy includes comedy-drama, which this protocol excludes, and closure queries risk the 60-second service limit. Q5151421 (theatrical comedy) was not chosen because it describes stage works.
2. **Animated flag uses two classes.** Q581714 (animated series) and Q117467246 (animated television series). The second is recent (1 sitelink), so many older series are likely tagged only with the first. Step 2 reports how many titles each class catches.
3. **Candidates for the non-verbal stratum (S3).** Wikidata has no property that marks a series as non-verbal, so S3 candidates are generated mechanically and then coded by humans: eligible series tagged slapstick, or flagged animated, ranked by Wikipedia editions (top 25), plus every seed title provisionally labelled non-verbal that passes the eligibility rules. This rule will miss non-verbal series tagged with neither; that limit on coverage is reported.
4. **Missing first-broadcast date.** A series with neither start time (P580) nor publication date (P577) fails criterion 3 and is logged as "no date", not silently kept.
5. **Coverage count uses Wikipedia editions only.** Criterion 4 counts Wikipedia sitelinks (English plus at least 5 others), not all Wikimedia sitelinks.

### Amendment 2 (2026-12-03, after the first selection run, before any pageview data for the pool)

**Status: post-hoc.** Made after seeing the composition of the first candidate pool (run corpus_20261203T142155Z_26744c), so it is weaker than amendment 1. No pageview or other outcome data for pool items had been fetched or inspected. Each change concerns what the corpus is meant to measure, not results, and before/after counts are written to `research/corpus/amendment2_effects.json`.

1. **Non-verbal candidates no longer use "animated".** In the first run, 612 of 1,317 eligible series were flagged animated, and the non-verbal shortlist was led by dialogue-heavy cartoons. Animated is not a signal of non-verbal comedy. New signals: original language of work (P364) or language (P407) = "no linguistic content"; slapstick genre; a seed title provisionally labelled non-verbal. Human coding still decides.
2. **Seasons and sub-series are excluded (criterion 6).** An item that is a television series season, or is part of (P179, P361) another item in the pool, is excluded, because it double-counts a franchise (example in the first run: *Blackadder II* beside *Blackadder*).
3. **Audience stratification (2x2).** Strata S2/S3 are replaced by four cells: verbal or non-verbal, by children's or adult/general audience. Children's audience is flagged from chosen Wikidata genres (children's television series and related genres). Reason: in the first run, children's programmes led the British verbal shortlist, so a verbal versus non-verbal comparison would be mixed up with audience age. Verbal cells keep the UK-origin rule; non-verbal cells have no origin rule. S1 (Rowan Atkinson) is unchanged. Up to 15 candidates per cell go to human coding; up to 10 per cell are kept after coding.
4. **Edition counts flagged for review.** Eligible items in the top 5% by Wikipedia editions are flagged for a human check of stub inflation (example: a Brazilian cartoon listed with 106 editions).
5. **Identifier choice for new concepts by written rule.** IDs for "no linguistic content", "television series season" and the children's genres are chosen by `phase2_resolve_ids --auto`: exact English label, excluding items typed as disambiguation pages, albums, songs, people, ships, characters, articles, names, films, books or paintings; then the most sitelinks. Each choice is marked `chosen_by=auto_rule` in `id_candidates.csv` and can be overridden by hand.

### Amendment 3 (2026-12-05, before any coding)

1. **Audience is coded by hand.** The first amendment-2 run showed that Wikidata's children's genres flag only 230 of 1,313 eligible series and miss clear cases, and that the slapstick tag also catches dialogue-heavy shows. Mechanical flags therefore only propose candidates. Each shortlisted series is coded for `dialogue` (verbal, nonverbal, mixed, unsure) and `audience` (children, adult_general, unsure), with an evidence quote of at most 25 words. Cells are assigned from the codes, not from the flags.
2. **Single coder.** Coding is done by one person (Nahian Ibnat). No inter-rater reliability can be reported; this is stated wherever corpus-based results appear. This replaces the two-coder rule.
3. **Blind, randomised sheet.** The coding sheet hides the mechanical cell, flags and edition counts, and lists items in a random order whose seed is recorded in `research/corpus/coding_sheet_meta.json`.
4. **Exclusions by the coder** (for example: not a comedy, a duplicate, an edition count that looks inflated) are allowed with a written reason and are kept in `coding_results.csv`.
5. **Cell rules.** Rowan Atkinson series form S1 regardless of codes. Mixed or unsure codes are not assigned to a cell. Verbal cells keep the UK-origin rule. At most 10 series per 2x2 cell are kept, ranked by Wikipedia editions.
6. **Display.** Titles carry the first-broadcast year to separate same-name series (for example the 1981 and 2015 *Danger Mouse*).
