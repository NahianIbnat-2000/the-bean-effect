-- One row per (edition, month); latest extraction wins (the source can revise, e.g. bot reclassification).
with ranked as (
    select *, row_number() over (partition by project, period_start
                                 order by _extracted_at desc, _source_sha256) as rn
    from {{ ref('stg_edition_totals') }}
    where granularity = 'monthly' and agent = 'user' and access = 'all-access'
)
select project, lang, period_start, views as edition_views, _bronze_partition, _extracted_at
from ranked where rn = 1
