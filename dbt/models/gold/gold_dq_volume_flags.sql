-- Phase 3, criterion C4: month-on-month jumps flagged, not failed.
-- Grain: series x edition x month. A flag needs the previous calendar month to be
-- present (a month the API omitted is not treated as zero), at least 1,000 views
-- in one of the two months, and a ratio above 3 in either direction.
-- Flags are for inspection: a jump can be real (a broadcast, a viral clip) or an
-- artefact (bot traffic counted as user traffic, a title change).
with m as (
    select qid, series_title, cell, project, period_start, views_total,
           lag(views_total) over w as prev_views,
           lag(period_start) over w as prev_month
    from {{ ref('gold_entity_attention_total_monthly') }}
    window w as (partition by qid, project order by period_start)
)
select qid, series_title, cell, project, period_start, prev_views, views_total,
       case when prev_views > 0 then views_total::double / prev_views end as ratio,
       case when views_total > prev_views then 'jump_up' else 'jump_down' end as direction,
       current_timestamp as built_at
from m
where prev_month = period_start - interval 1 month
  and greatest(views_total, prev_views) >= 1000
  and (views_total > 3 * prev_views or prev_views > 3 * views_total)
