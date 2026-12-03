# THE BEAN EFFECT — PHASE 0 REVIEW AND REVISED IMPLEMENTATION INSTRUCTIONS

I have reviewed the Phase 0 feasibility findings.

I approve the transition to an open-data-first architecture with conditional research extensions.

The project remains:

**THE BEAN EFFECT**

**Tagline:** Comedy without borders. Data beyond words.

**Theme:** Organised Chaos — British Retro Meets Modern Data Engineering.

Do not change the project name, visual identity or primary emphasis on data engineering.

The feasibility findings should reshape the implementation strategy, not diminish the engineering ambition.

## 1. Approved architectural changes

Proceed with the following changes:

- Remove MinIO.
- Remove the requirement for an always-on FastAPI backend.
- Retain Apache Airflow.
- Retain Docker Desktop with WSL 2.
- Retain DuckDB as the analytical warehouse.
- Retain Apache Parquet.
- Retain dbt for transformations.
- Retain Python, SQL and Polars.
- Retain automated testing and GitHub Actions.
- Use local-first infrastructure.
- Publish permitted analytical outputs through GitHub Pages.

Avoid introducing infrastructure that is disproportionate to the actual data volume.

Document these architectural decisions in formal Architecture Decision Records.

## 2. Establish two independent implementation tracks

### Track A — Open Data Engineering Platform

This is the mandatory project core.

It must function independently of YouTube Researcher Program approval, the Derived Metrics amendment or Google Trends access.

Prioritise:

- Wikimedia Analytics.
- Wikidata.
- TVmaze.
- Other genuinely open and relevant datasets identified during further source investigation.

IMDb may be used internally only where its terms permit. Do not publish restricted IMDb datasets or derived tables without appropriate permission.

Create a complete end-to-end data engineering platform using these sources.

### Track B — Extended Audience Research

This track is conditional on obtaining the necessary permissions.

Potential functionality includes:

- YouTube engagement history.
- Multilingual audience analysis.
- Sentiment analysis.
- Cross-channel comparisons.
- Linguistic diversity metrics.
- The Bean Index.
- Classic-versus-animated audience comparisons.
- Predictive engagement modelling.
- Regional Google Trends research.

Do not make Track A dependent on Track B.

Do not publish placeholder research findings while waiting for approval.

## 3. YouTube research access

Prepare a complete YouTube Researcher Program application package.

Include:

- Project title.
- Research abstract.
- Research objectives.
- Academic motivation.
- Proposed methodologies.
- Required API endpoints.
- Estimated data volumes.
- Required retention periods.
- Proposed comparison groups.
- Privacy protection measures.
- Data governance procedures.
- Publication plans.
- Institutional eligibility requirements.

Verify my current eligibility through CEU before representing me as an eligible student or researcher.

Do not invent institutional affiliations, research appointments, supervisors or ethics approvals.

Prepare the application materials for my review. Do not submit anything on my behalf without explicit approval.

In parallel, investigate the Derived Metrics amendment as a fallback.

Review the current official documentation:

https://developers.google.com/youtube/terms/derived-metrics-policy

Explicitly establish whether the proposed research use case permits:

- Linguistic diversity metrics.
- Entropy calculations.
- Sentiment analysis.
- Custom composite indices.
- Cross-content-owner comparisons.
- Historical statistical snapshots.
- Publication of aggregated analytical findings.
- Retention of derived metrics.
- Entity resolution metadata.

Do not interpret approval for one analytical use case as unrestricted approval for all research activities.

Maintain written evidence of applicable permissions.

## 4. Introduce a new signature feature: The Compliance Engine

Turn the data access limitations into a major data engineering achievement.

Implement a policy-aware data governance system that automatically enforces source-specific restrictions.

Create a machine-readable source policy registry.

For each source and data category, maintain:

- Source identifier.
- Applicable licence.
- Policy reference URL.
- Policy version.
- Date last verified.
- Permission status.
- Permitted ingestion operations.
- Permitted transformations.
- Permitted aggregation operations.
- Retention period.
- Refresh requirements.
- Publication permissions.
- Redistribution permissions.
- Attribution requirements.
- Approval dependencies.
- Required deletion procedures.

Implement a policy decision layer that evaluates whether an operation is permitted before it executes.

The system should support decisions such as:

- Allow ingestion.
- Allow internal processing.
- Allow temporary storage.
- Allow retention until a defined expiry date.
- Allow aggregation.
- Allow public export.
- Block transformation.
- Block publication.
- Require additional permission.
- Require manual review.

Unknown permissions must default to blocking the affected operation.

## 5. Implement automated data lifecycle management

Develop a dedicated Airflow workflow for policy enforcement.

Implement:

- Record-level or dataset-level expiry timestamps.
- Automated retention checks.
- Refresh scheduling.
- Expired-data deletion.
- Restricted-data quarantine.
- Deletion audit trails.
- Dependency-aware cleanup.
- Public-export validation.
- Licence attribution checks.
- Permission-change handling.

Ensure deletion procedures cover applicable copies, caches, temporary files, database tables, Parquet files, backups and derived outputs.

A deletion event must not be considered successful merely because a record disappears from the main warehouse table.

Do not retain restricted information inside audit logs.

Create automated tests demonstrating that prohibited data cannot accidentally enter a public website export.

Use synthetic fixtures to test restricted-data handling without violating actual source policies.

## 6. Build a Compliance Observatory

Add a new website subsection under Behind the Bean.

Call it:

**The Rulebook — Even Chaos Has Rules**

This section should demonstrate:

- Source licensing.
- Dataset permissions.
- Retention requirements.
- Data lifecycle policies.
- Automated compliance checks.
- Publication eligibility.
- Data deletion workflows.
- Policy dependencies.
- Research approval status.

Display only safe, genuine operational metadata.

Use the established British retro theme, with archival folders, restrained editorial typography and document-inspired visual elements.

Avoid presenting the system as legally certified or guaranteed compliant.

Explain that it implements technical controls based on reviewed source policies.

## 7. Expand the open-data research design

Do not allow the project to become a tiny episode catalogue simply because YouTube access is uncertain.

Investigate a meaningful comparative entertainment corpus using open sources.

Potential comparison subjects include:

- Mr. Bean.
- Blackadder.
- Rowan Atkinson's other television works.
- Other British comedy programmes.
- Non-verbal or predominantly visual comedy franchises.
- Dialogue-driven comedy franchises.
- Animated comedy programmes.

Build a transparent selection methodology before constructing the comparison corpus.

Use Wikidata to investigate:

- Entertainment entities.
- Production countries.
- Original languages.
- Release dates.
- Cast relationships.
- Franchise relationships.
- Media formats.
- Linked identifiers.
- Language-edition article availability.

Use Wikimedia Analytics to investigate:

- Historical article attention.
- Language-edition pageviews.
- Attention persistence.
- Seasonal variation.
- Attention concentration.
- Cross-franchise attention patterns.
- Changes around documented releases and relevant events.

Clearly distinguish Wikimedia attention from television viewership, YouTube engagement and actual international audience size.

Wikipedia language editions are not equivalent to countries.

Do not interpret pageview requests as unique individuals.

Handle missing articles, redirects, article renaming and language-edition coverage differences.

## 8. Develop an open-data research question

Create an independently answerable research question that does not require YouTube.

Proposed question:

**How does digital attention to Mr. Bean differ across Wikipedia language editions and over time, compared with other comedy franchises?**

Potential secondary questions:

- Does Mr. Bean demonstrate persistent multilingual digital attention?
- How concentrated is attention across Wikipedia language editions?
- Does attention decay differently for older comedy franchises?
- How do animated and live-action entertainment entities differ in observable attention?
- How do language-edition coverage and article availability influence measured popularity?

These questions must undergo a feasibility and methodological assessment before implementation.

Where permitted, calculate diversity and concentration metrics using Wikimedia data rather than restricted YouTube data.

Maintain a clear separation between Wikimedia-based research and YouTube-based research.

Do not silently substitute one outcome variable for another while claiming to answer the original hypothesis.

## 9. Create a substantial historical data pipeline

Investigate the maximum reliable historical coverage available through the Wikimedia Analytics API.

Construct a panel dataset at an appropriate grain, potentially:

Entertainment entity × Wikipedia language edition × Date.

Evaluate:

- Number of verified entertainment entities.
- Number of available language editions.
- Historical date coverage.
- Missing observations.
- Article mapping quality.
- API limits.
- Storage requirements.
- Expected processing times.

Calculate realistic record volumes from verified pilot results.

For example, a hypothetical panel containing 30 entities, 30 language editions and 3,000 daily observations could have a theoretical maximum of 2.7 million records before accounting for missing coverage.

This is a sizing illustration, not a dataset target or a verified observation count.

Do not increase data volume by fabricating observations or constructing meaningless Cartesian products.

## 10. Strengthen entity resolution

Treat the small original live-action episode catalogue as an opportunity for exhaustive validation.

First verify the precise number of original episodes, specials and compilations, and document the inclusion criteria.

Develop:

- A canonical episode registry.
- Cross-source identifiers.
- Series and episode relationships.
- Language-edition article mappings.
- Redirect resolution.
- Alias resolution.
- Title normalisation.
- Compilation-to-episode relationships where supported.
- Ambiguity detection.

Create a complete manually reviewed reference set for the canonical live-action catalogue.

Additionally, construct larger evaluation sets from animated content, comparative entertainment entities and cross-language article mappings where feasible.

Report:

- Precision.
- Recall.
- F1 score.
- Coverage.
- Unresolved entities.
- False-positive matches.
- False-negative matches.
- Ambiguity rates.

Ensure evaluation measures do not confuse matching coverage with matching accuracy.

Where manual review is required, provide review sheets for my verification.

Do not represent AI-generated labels as independent human ground truth.

## 11. Investigate official YouTube channels

Subject to applicable access permissions, create a verified registry of official Mr. Bean channels.

Include:

- Channel ID.
- Channel name.
- Official URL.
- Primary language.
- Content focus.
- Ownership verification evidence.
- Public video availability.
- Upload playlist identifier.
- Verification date.

Investigate the main channel and official Arabic, French, German, Portuguese, Spanish and other language-specific channels.

Do not assume common branding proves common legal content ownership.

Confirm the actual accessible video count through permitted API operations.

Replace the provisional 20,000-video estimate with measured results when available.

Distinguish:

- Publicly listed videos.
- Successfully retrieved videos.
- Unavailable videos.
- Duplicate identifiers.
- Videos excluded by policy.
- Videos with unavailable comment data.

## 12. Validate API batching and quota assumptions

Conduct a controlled API integration test for `videos.list`.

Test appropriate request sizes, including:

- 1 video ID.
- 10 video IDs.
- 25 video IDs.
- 50 video IDs.

Record:

- HTTP response status.
- Returned record count.
- Missing identifiers.
- Request duration.
- Quota cost.
- Error behaviour.

The official `maxResults` parameter limit must not be used as proof of the maximum number of comma-separated IDs accepted by the `id` parameter.

Confirm the actual supported batch behaviour.

Use the results to revise the quota model.

Do not use third-party channel trackers as authoritative measurements of the available video catalogue.

## 13. Investigate comment availability

If permitted, conduct an initial comment-availability audit.

Compare:

- Original live-action content.
- Animated content.
- Shorts.
- Compilations.
- Language-specific channels.
- Other relevant content categories.

Distinguish:

- Comments available.
- Comments disabled.
- Content designated made for kids, where verifiable.
- Comments unavailable for other reasons.
- API errors.
- Unknown status.

Do not treat missing comments as zero audience engagement.

Do not infer that every video with disabled comments is necessarily designated made for kids.

If animated content lacks meaningful comment coverage, suspend the original H5 comparison rather than forcing a biased analysis.

## 14. Revise the research hypothesis registry

For every original research question and hypothesis, assign one status:

- Feasible using open data.
- Feasible under default access.
- Requires additional permissions.
- Requires prospective data collection.
- Requires methodological redesign.
- Insufficient data.
- Suspended.

Record the reason, dependencies and alternative analytical approaches.

Do not remove unsuccessful hypotheses from the research history.

Maintain transparency about how the original research design evolved following the feasibility assessment.

## 15. Comparison group decisions

Blackadder remains a promising candidate because of its shared lead actor with Mr. Bean.

However, the presence of the same lead actor does not eliminate all confounding.

Account for differences in:

- Genre.
- Distribution.
- Release period.
- Audience composition.
- Channel strategy.
- Runtime.
- Franchise characteristics.
- Content availability.

Do not claim that shared casting creates a controlled experiment.

Shaun the Sheep should remain an exploratory comparison candidate, particularly for the open-data research track.

Select additional comparison entities through documented and reproducible inclusion criteria rather than convenience.

Do not collect or combine restricted cross-owner YouTube data without the relevant permission.

## 16. Revised website priorities

Preserve the Organised Chaos theme.

The initial public website should prioritise:

1. Homepage — Serious Data. Silly Business.
2. The Bean Universe — Entertainment entity catalogue.
3. Bean Without Borders — Open-data multilingual attention analysis.
4. Behind the Bean — Engineering architecture.
5. Mission Control — Actual pipeline execution reports.
6. The Bean Archive — Data catalogue and schema explorer.
7. The Rulebook — Data governance and compliance.
8. Engineering Benchmark Lab — Measured engineering performance.
9. Research Hub — Findings, methodology and limitations.

The following sections remain conditional:

- Lost in Translation — YouTube comment NLP.
- The Comedy Lab — Expanded engagement research.
- Classic vs Cartoon — Comment-based audience comparisons.
- The Bean Index — YouTube-derived composite metrics.
- Predictive engagement models.

Do not create empty sections merely to preserve the original navigation.

Use a concise research roadmap to explain planned extensions.

## 17. Revised implementation roadmap

### Phase 1 — Open Data Foundation

- Repository and development environment.
- Docker and Airflow setup.
- Source registry.
- Policy registry.
- Licence registry.
- Canonical entity schema.
- Wikimedia, Wikidata and TVmaze pilot connectors.
- Source-level integration tests.
- Verified historical coverage.
- Initial warehouse design.

### Phase 2 — Production-Oriented Data Pipelines

- Automated ingestion.
- Incremental processing.
- Bronze, Silver and Gold layers.
- Partitioning.
- Entity resolution.
- Data lineage.
- Error handling.
- Data contracts.

### Phase 3 — Governance and Reliability

- Compliance Engine.
- Automated data retention.
- Publication controls.
- Data quality tests.
- Pipeline failure recovery.
- Monitoring.
- Engineering benchmarks.
- Reliability reporting.

### Phase 4 — Open Data Research and Public Website

- Historical attention datasets.
- Comparative research.
- Multilingual Wikimedia analytics.
- Research robustness checks.
- Organised Chaos frontend.
- Mission Control.
- The Rulebook.
- Interactive data catalogue.
- GitHub Pages deployment.

At the end of Phase 4, The Bean Effect must be a complete, independently useful portfolio project.

### Phase 5 — Conditional YouTube Integration

Proceed only when the relevant access, permissions and research feasibility are confirmed.

### Phase 6 — Extended Computational Research

Implement additional multilingual NLP, comparative engagement analysis and predictive modelling only where justified and permitted.

## 18. Mandatory acceptance tests

Before declaring the open-data platform complete, demonstrate:

- Reproducible ingestion of genuine source data.
- Successful scheduled pipeline execution.
- Idempotent reruns.
- Incremental processing.
- Verified entity resolution.
- Source-specific policy enforcement.
- Successful rejection of prohibited exports.
- Automated licence attribution.
- Correct handling of expired data using test fixtures.
- Actual data quality test outcomes.
- Authentic operational metrics.
- Reproducible engineering benchmarks.
- Correctly documented analytical findings.
- Public website functionality.
- No restricted data exposed in public repositories or website assets.

Set quantitative acceptance thresholds after the pilot, before evaluating the final system.

Do not lower thresholds retrospectively merely to report success.

## 19. Immediate instructions

Proceed with Phase 1.

Before implementing substantial changes:

1. Update the original project specification.
2. Update the risk register.
3. Create the revised research hypothesis registry.
4. Document the two-track architecture.
5. Prepare the research-access application package.
6. Establish the source policy registry.
7. Verify open-data historical coverage using real API responses.
8. Define the initial comparison entertainment corpus.
9. Propose measurable Phase 1 acceptance criteria.
10. Implement the Phase 1 infrastructure and pilot connectors.

Do not wait for YouTube approval before starting the open-data platform.

After Phase 1, provide the standard implementation report, including actual data volumes, tests, engineering challenges, unresolved issues and evidence supporting the readiness assessment.

The central objective remains unchanged:

Build a technically rigorous, memorable and independently verifiable data engineering platform.

**The Bean Effect — Making sense of nonsense, one dataset at a time.**