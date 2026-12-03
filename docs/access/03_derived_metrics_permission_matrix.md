# Derived Metrics amendment: permission matrix (fallback route)

Documents read: *Derived metrics and data storage policy* (last updated 2026-09-14) and *YouTube API Services Developer Policies* (last updated 2026-11-06), read 2026-12-02/03.
**This matrix is an interpretation for planning. It is not a grant of permission.** Each "Plausible" or "Unclear" row needs written confirmation from YouTube before the Compliance Engine is changed.

Key facts from the documents:
- The amendment is opt-in through a support form ("Analytics & Reporting" use case) and the Developer Policies describe the extra allowances as applying to audited analytics developers who applied.
- It amends storage rules III.E.4.b–d only. It says nothing about III.E.2 (aggregation across content owners).
- Statistics (views, likes, subscriber and comment counts) and derived metrics may be stored up to 36 months; titles, descriptions, creator names and comment text stay under the 30-day rule.
- Derived metrics must be distinguished from API data and must not relabel raw API data.
- NLP on comments and aggregate sentiment are named as acceptable; profiling users on protected attributes is forbidden.

| Proposed use | Assessment | Basis | Engine setting if amendment granted |
|---|---|---|---|
| Linguistic diversity metrics | **Unclear → ask** | Not named; closest are "custom channel scores and ratios" and NLP on comments | require_review |
| Entropy calculations | **Unclear → ask** | Same as above; entropy is a score built from API-derived counts | require_review |
| Sentiment analysis (aggregate) | **Plausibly permitted** | Viewer sentiment analysis named; no protected-attribute profiling | allow (aggregate only) |
| Custom composite index (Bean Index) | **Plausibly permitted** | Custom scores allowed if they add analysis and are distinguished from API data | require_review |
| Cross-content-owner comparisons | **Not established** | III.E.2.b not amended; leaderboard text mentions comparing channels but does not address different owners | block |
| Historical statistical snapshots | **Plausibly permitted** | Statistics storable up to 36 months | allow_until 36 months |
| Publication of aggregated findings | **Unclear → ask** | No general rule on public display; must distinguish derived metrics | require_review |
| Retention of derived metrics | **Plausibly permitted** | Derived metrics storable up to 36 months | allow_until 36 months |
| Entity-resolution metadata (video → episode links) | **Unclear → ask** | Categorisation/tagging allowed if additive and distinct; source titles still 30 days | require_review; titles expire at 30 days |

Conclusion: the amendment alone does not support H1, because H1 needs a cross-owner comparison, which the amendment does not address. It could support Mr Bean-only work (single owner, if ownership is verified) such as sentiment and engagement history.

Questions to put to YouTube in writing if this route is taken:
1. Does acceptance permit comparing statistics and derived metrics across channels owned by different content owners, given III.E.2.b?
2. Are entropy-based language-diversity scores computed from comment NLP acceptable derived metrics?
3. May aggregate derived metrics be published on a public research website and in an academic paper?
4. May a mapping from video IDs to external episode identifiers be retained beyond 30 days if titles are deleted?
