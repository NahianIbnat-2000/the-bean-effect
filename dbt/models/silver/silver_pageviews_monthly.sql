-- One row per (project, article, month). If the same month was fetched in
-- several extractions, keep the most recent extraction (source may revise).
with ranked as (
    select *,
           row_number() over (partition by project, article, period_start
                              order by _extracted_at desc, _source_sha256) as rn
    from {{ ref('stg_pageviews') }}
    where granularity = 'monthly' and agent = 'user' and access = 'all-access'
)
select project, lang, article, period_start, views,
       _bronze_partition, _source_sha256, _extracted_at
from ranked where rn = 1
