-- Requested English title -> canonical title -> Wikidata QID (redirect resolution).
with ranked as (
    select *, row_number() over (partition by requested_title order by _extracted_at desc) as rn
    from {{ ref('stg_article_summary') }}
)
select requested_title,
       title                        as resolved_title,
       canonical                    as canonical_slug,
       wikibase_item                as qid,
       pageid,
       type                         as page_type,
       (requested_title <> title)   as was_redirected_or_renamed,
       _bronze_partition
from ranked where rn = 1
