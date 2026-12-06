# Source registry (generated from policy registry 2026-12-03.1)

Do not edit by hand: run `python scripts/render_source_registry.py`.

| Source | Category | Licence | Status | Retention (days) | ingest | retain | aggregate | derive_metric | combine_cross_owner | public_export | redistribute | Last verified | Policy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| wikimedia_pageviews | pageviews | CC0-1.0 | granted_by_licence | none | allow | allow | allow | allow | block* | allow | allow | 2026-12-02 | [link](https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/documentation/access-policy.html) |
| wikimedia_pageviews | aggregate | CC0-1.0 | granted_by_licence | none | allow | allow | allow | allow | block* | allow | allow | 2026-12-06 | [link](https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/documentation/access-policy.html) |
| wikipedia_rest | summary | CC-BY-SA-4.0 | pending_review | none | allow | allow | allow | allow | block* | require_review | require_review | not reviewed | [link](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use) |
| wikipedia_rest | langlinks | CC-BY-SA-4.0 | pending_review | none | allow | allow | allow | allow | block* | require_review | require_review | not reviewed | [link](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use) |
| wikipedia_rest | redirects | CC-BY-SA-4.0 | pending_review | none | allow | allow | allow | allow | block* | require_review | require_review | not reviewed | [link](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use) |
| wikidata | entities | CC0-1.0 | granted_by_licence | none | allow | allow | allow | allow | block* | allow | allow | 2026-12-02 | [link](https://www.wikidata.org/wiki/Wikidata:Data_access) |
| wikidata | query_results | CC0-1.0 | granted_by_licence | none | allow | allow | allow | allow | block* | allow | allow | 2026-12-02 | [link](https://www.wikidata.org/wiki/Wikidata:Data_access) |
| tvmaze | shows | CC-BY-SA-4.0 | granted_by_licence | none | allow | allow | allow | allow | block* | allow | allow | 2026-12-02 | [link](https://www.tvmaze.com/api) |
| tvmaze | episodes | CC-BY-SA-4.0 | granted_by_licence | none | allow | allow | allow | allow | block* | allow | allow | 2026-12-02 | [link](https://www.tvmaze.com/api) |
| imdb | title_metadata | IMDb-non-commercial | granted_personal_non_commercial | none | allow | allow | require_review | require_review | block* | block | block | 2026-12-02 | [link](https://help.imdb.com/article/imdb/general-information/can-i-use-imdb-data-in-my-software/G5JTRESSHJBBHTGX) |
| imdb | ratings | IMDb-non-commercial | granted_personal_non_commercial | none | allow | allow | require_review | require_review | block* | block | block | 2026-12-02 | [link](https://help.imdb.com/article/imdb/general-information/can-i-use-imdb-data-in-my-software/G5JTRESSHJBBHTGX) |
| youtube_default | video_metadata | YouTube-API-ToS | default_terms | 30 | allow | block | block | block | block | require_review | block | 2026-12-02 | [link](https://developers.google.com/youtube/terms/developer-policies) |
| youtube_default | statistics | YouTube-API-ToS | default_terms | 30 | allow | block | block | block | block | require_review | block | 2026-12-02 | [link](https://developers.google.com/youtube/terms/developer-policies) |
| youtube_default | comments | YouTube-API-ToS | default_terms | 30 | require_permission | block | block | block | block | block | block | 2026-12-02 | [link](https://developers.google.com/youtube/terms/developer-policies) |
| youtube_researcher | program_data | YouTube-Researcher-Program-Terms | not_applied | 30 | require_permission | require_permission | require_permission | require_permission | require_permission | require_review | block | 2026-12-02 | [link](https://research.youtube.com/policies/terms) |
| google_trends | search_interest | Google-Trends-API-alpha | not_applied | none | require_permission | block* | block* | block* | block* | block* | block* | 2026-12-02 | [link](https://developers.google.com/search/apis/trends) |
| synthetic | restricted_fixture | test-only | test_only | 30 | allow | block | block | block | block* | block | block | 2026-12-03 | [link](tests/fixtures/README.md) |

`block*` = not listed, so blocked by default.
