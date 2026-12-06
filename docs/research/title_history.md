# Title history: renamed articles and redirects

**Why.** A pageview of a redirect is recorded for the redirect title, not for the target page, and the pageviews API does not roll redirect views into the target (Wikimedia Pageviews Analysis FAQ; Analytics API page-view concepts). A renamed article's former title becomes a redirect, so its pre-rename history sits under that title.

**Rule.** Total attention to a series in an edition, per month = views of the current article title + views of every title that redirects to it.

**Included:** redirects to the whole article in the main namespace (former titles, alternative names, misspellings).
**Excluded:** redirects to a *section* of the article (they carry a fragment, e.g. a character's section): they measure a sub-topic.

**Known limits.**
1. A title that redirects now may earlier have been a separate article about something else; its old views would then be wrongly added. Detecting this needs page history and is not done; the share of attention from redirects is reported per series so the effect is visible.
2. Redirects deleted before the fetch date are not found.
3. Article and redirect views are both kept (`views_article`, `views_redirects`), never only the sum.

## Amendment 1 (2026-12-05, after the first redirect audit, before any attention measure)

**Why.** The first run included every whole-article redirect and added 9.3% to the corpus total. A per-series list of the six highest-traffic redirects showed two kinds. Most are the series' own names: former titles (`The Office (UK TV series)`, `Мистер Бин (телесериал)`), spellings (`Mr bean`, `Faulty Towers`) and local titles (`La oveja Shaun`, `Buurman en buurman`). Some name a different thing that has no article of its own in that edition: a sequel series (`Yes, Prime Minister`, `首相你想點`), people (`Silvio Mazzola`), companies (`Trickfilmstudio`, `Little Britain Productions`), characters (`Annie Hacker`, `Miss Tibbs & Miss Gatsby`), in-universe concepts (`Silicon Heaven`) and sub-topic lists (`Little Britain locations`). Their views measure attention to that thing, and whether it gets its own article differs by edition, so including them would make the definition of the series differ across editions.

**Rule.**
1. *Name variants are included automatically.* A redirect is a name variant when, after case folding, accent removal, dropping a bracketed disambiguator and removing punctuation, it equals a known name of the series (any Wikidata label or alias in any language, or any Wikipedia title of the series), or is a near spelling (similarity ratio at least 0.85, names of 6+ characters).
2. *Other redirects with at least 1,000 views (whole period) are coded by hand* on a blind sheet (no view counts, random order, seed recorded in `research/corpus/redirect_sheet_meta.json`). Codes: `same_work` (included); `other_work` (sequel, spin-off, film, special), `person`, `organisation`, `character`, `in_universe`, `subtopic`, `unsure` (all excluded).
3. *High-impact redirects are always coded by hand,* even when the name matches: any redirect whose views reach 1% of the series' article views. A Wikidata alias can itself name a sequel, and these redirects move the totals most.
4. *Remaining redirects below 1,000 views are excluded* as unreviewed. The views dropped this way are reported.
5. The bare franchise name in an edition (for example `Mr. Bean` in pt) is a name variant and is included. In English the bare name is the article itself, so including it elsewhere keeps the editions comparable.

**Rename check.** For each included redirect that carries at least 10% of its series' redirect views, yearly views of the article title and the redirect are printed side by side. A former title shows the expected switch: views under the redirect before the rename and under the article after it.

**Coder.** One coder (Nahian Ibnat), as in corpus amendment 3; no inter-rater reliability is reported.

**Coding as done (2026-12-06).** 46 redirects were coded with the full code set: `same_work` 17 (included); excluded: `in_universe` 9, `other_work` 7, `character` 6, `organisation` 2, `subtopic` 2, `person` 1, `unsure` 2. A first pass used the short codes `keep` / `exclude`; it was recoded with the same inclusion decisions so that exclusions carry a reason. The script still accepts `keep` and `exclude`.

## Amendment 2 (2026-12-06, after the first attention measures, before any interpretation)

**Why.** The first run of the measures showed two series whose English article had almost no views early in the window: *Little Britain* (93 views in 2016, 211,088 in 2025) and *The Thin Blue Line* (first views in 2021; 86% of the series' 2025 views). The redirect method finds only titles that redirect to the article *today*. When a former title now holds something else (a disambiguation page, another article), its pre-move views are lost and the series appears to gain attention at the move.

**Rule.**
1. *Candidates.* For every panel article, the edit summaries of its revisions since 2015-07 are read. A move leaves a summary that links the old title and then the new one. Only the two links are used, never the words, because the wording is in each wiki's language.
2. *Verification.* A candidate counts only if the move log of the old title records a move to the new title in the main namespace. The log timestamp is the move date.
3. *Use.*
   - A former title that is today an included redirect: already counted; nothing changes.
   - A former title that is today a redirect *excluded* by the redirect review: re-included. A logged former title of the article is the same work by definition; the override is recorded in `research/corpus/title_moves.csv` (status `override_excluded_redirect`).
   - A former title that no longer redirects to the article (status `date_bounded`): its views count only for months up to and including the month of the move.
4. `views_former_titles` is stored next to `views_article` and `views_redirects`.

**Limits.** A summary that puts the new title first, or a move whose summary was hidden, is missed. Moves before 2015-07 are irrelevant to the window and are not read. In the month of a move, views of the old and the new title are both counted; they cover different days of that month.
