-- Volume flags against a 12-month baseline (added after the spike check, Dec 2026).
-- The month-on-month rule (gold_dq_volume_flags, criterion C4) compares a month only
-- with the month before, so after a one-month burst it flags the return to normal
-- (Little Britain, July 2020) rather than the burst (June 2020). This rule compares
-- each month with the median of the 12 calendar months before it.
-- Grain: series x edition x month. A flag needs at least 6 of those 12 months present
-- (a month the API omitted is not treated as zero), at least 1,000 views in the month
-- or as the baseline, and a ratio above 3 in either direction.
-- Flags are for inspection, not failures; C4 is unchanged.
with m as (
    select qid, series_title, cell, project, period_start, views_total,
           median(views_total) over w as baseline,
           count(*) over w as baseline_months
    from {{ ref('gold_entity_attention_total_monthly') }}
    window w as (partition by qid, project order by period_start
                 range between interval 12 month preceding and interval 1 month preceding)
)
select qid, series_title, cell, project, period_start, baseline, baseline_months, views_total,
       case when baseline > 0 then views_total::double / baseline end as ratio,
       case when views_total > baseline then 'above_baseline' else 'below_baseline' end as direction,
       current_timestamp as built_at
from m
where baseline_months >= 6
  and greatest(views_total, baseline) >= 1000
  and (views_total > 3 * baseline or baseline > 3 * views_total)
