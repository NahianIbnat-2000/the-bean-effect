# DRAFT: YouTube Researcher Program application (for Nahian's review; NOT submitted)

> Placeholders in `[[double brackets]]` must be filled or removed by Nahian after CEU verification. No affiliation, supervisor or ethics approval is asserted in this draft.

## 1. Project title
The Bean Effect: Multilingual Audience Engagement with Predominantly Non-Verbal Comedy on YouTube

## 2. Applicant and institution
- Applicant: Nahian Ibnat
- Institutional affiliation: [[CEU affiliation category, as confirmed in writing by CEU]]
- Academic contact (optional): [[name, only with written consent]]
- Ethics status: [[approved / exempt / not required, with reference, as confirmed by CEU]]

## 3. Research abstract (≈200 words)
Comedy that relies on physical action rather than speech is often described as travelling easily across languages, but this claim has rarely been measured on platform data. This project studies the official YouTube channels of *Mr. Bean*, a predominantly non-verbal British comedy, and a pre-specified set of dialogue-driven and non-verbal comparison programmes. Using the YouTube Data API, it will collect public video metadata, engagement statistics and top-level public comments. Comments are processed into aggregate language distributions with two language-identification models and a hand-labelled evaluation sample, and summarised with entropy-based diversity indicators. The project asks whether non-verbal comedy is associated with a wider spread of comment languages than dialogue-driven comedy, how this differs between live-action and animated content, and how engagement evolves over time. All analysis is observational and reported as associations. Outputs are aggregate only: no individual comments, usernames or user-level profiles are published or retained beyond the permitted period. The work is part of an open, reproducible research platform whose data-governance controls enforce retention and publication rules in code.

## 4. Research objectives
1. Measure the distribution of comment languages on official channels of predominantly non-verbal and dialogue-driven comedy programmes (RQ1, H1).
2. Compare live-action and animated content where comment data exist (RQ2; H5 only if comment coverage is adequate).
3. Track engagement statistics prospectively over 12 months to study persistence (RQ4, RQ7).
4. Evaluate language-identification accuracy on short, informal, multilingual comments.

## 5. Academic motivation
Cross-cultural reach of audiovisual content is usually inferred from sales or broadcast data. Public comment language offers a different, platform-native lens, but it is noisy (short texts, code-switching, emoji) and confounded by channel strategy (localised channels). The project contributes a transparent measurement pipeline and an evaluation of its error, which are reusable for other cross-lingual media studies.

## 6. Methodology
- Pre-registered comparison corpus selected by written rules (`docs/research/corpus_selection.md`).
- Sampling: all public videos on listed official channels via uploads playlists; comments sampled per video with a fixed cap and time ordering; rarefaction to equal sample sizes before diversity measures.
- Language identification: fastText LID and GlotLID; label retained only on agreement above a confidence threshold; "unknown" class kept; ≥ 500 hand-labelled comments for evaluation.
- Measures: Shannon entropy, normalised entropy, effective number of languages, Herfindahl concentration, with bootstrap intervals.
- Models: descriptive comparisons, matched comparisons on upload year, duration and format, count models for engagement, cluster-robust inference at channel level. No causal claims.

## 7. Required API endpoints
`channels.list`, `playlistItems.list`, `videos.list`, `commentThreads.list` (top-level comments only). No `search.list`. No write endpoints. No OAuth user data.

## 8. Estimated data volumes and quota
[[Replace with measured numbers from the default-terms metadata probe: number of channels, public videos, videos with comments enabled.]]
Planning scenario (Phase 0, to be replaced): ~20,000 videos, comment sample on ~2,000 videos × 300 comments ≈ 600,000 comments; ≈ 1,000 quota units/day average.

## 9. Retention
Raw Program Data refreshed or deleted every 30 days until the analysis snapshot is fixed; comment text deleted once language labels and aggregate counts are computed; aggregates retained for the duration of the research and publication. Deletion is automated and logged without content.

## 10. Comparison groups
Strata from the corpus protocol: Rowan Atkinson programmes; British dialogue-driven comedies; predominantly non-verbal comedies; animated subsets. Shared lead actor is treated as a descriptive anchor, not a control.

## 11. Privacy protection
No usernames, channel IDs of commenters, profile images or reply chains stored beyond processing. Text is minimised (URLs and handles stripped) before language identification. No inference of nationality, ethnicity, age or any protected attribute. Language is never presented as location. Only aggregates with minimum cell sizes (≥ 50 comments) are published.

## 12. Data governance
Machine-readable policy registry and default-deny decision layer; Program Data never leaves the local machine; public repository and website contain no Program Data (CI export guard); approvals and their scope recorded in `configs/approvals.yaml` with written evidence.

## 13. Publication plan
Open-access working paper and an open methods repository; aggregate figures on the project website; courtesy copy to YouTube as required by the Program terms.

## 14. Institutional eligibility
[[To be completed only after CEU confirmation; see 01_eligibility_checklist.md.]]
