-- Coverage of the monthly attention panel by article: months observed vs months expected.
with bounds as (
    select min(period_start) as first_month, max(period_start) as last_month
    from {{ ref('silver_pageviews_monthly') }}
),
per_article as (
    select project, article, count(*) as months_observed,
           min(period_start) as first_obs, max(period_start) as last_obs,
           sum(views) as total_views
    from {{ ref('silver_pageviews_monthly') }}
    group by 1, 2
)
select p.*,
       datediff('month', b.first_month, b.last_month) + 1 as months_in_window,
       round(p.months_observed / (datediff('month', b.first_month, b.last_month) + 1), 4) as coverage_share
from per_article p cross join bounds b
