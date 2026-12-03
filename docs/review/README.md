# Review sheets for Nahian

These sheets need a human decision. Columns starting `proposed_` are machine suggestions and are **not** ground truth. Fill `reviewer_class`, `reviewer`, `review_date` (and a note if you disagree). Only reviewed rows enter evaluation sets.

| Sheet | Decision needed |
|---|---|
| `review_sheet_live_action_specials.csv` | Class of each of the 21 TVmaze "specials" (canonical inclusion criteria: only the 14 regular episodes are canonical episodes; specials are linked entities) |
| `review_sheet_dialogue_coding.csv` | Verbal / non-verbal code with cited evidence for each seed entity (protocol in docs/research/corpus_selection.md). A second human coder is needed for agreement statistics. |

Suggested allowed values for `reviewer_class` (specials): `compilation`, `short_sketch_or_special`, `documentary_or_retrospective`, `other_appearance`, `canonical_episode`, `exclude`.
