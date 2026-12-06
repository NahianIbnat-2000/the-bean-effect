-- Grain: series x edition x month. Total attention =
--   article views
-- + views of included redirects (a redirect view is not counted for the target page)
-- + views of date-bounded former titles, only for months up to the move month
--   (former titles that no longer redirect to the article; title-history amendment 2).
-- All parts are kept for transparency.
with redirect_views as (
    select r.qid, r.project, p.period_start, sum(p.views) as views_redirects,
           count(distinct r.redirect) as redirects_with_views
    from {{ ref('stg_redirect_targets') }} r
    join {{ ref('silver_pageviews_monthly') }} p on p.project = r.project and p.article = r.redirect
    group by 1, 2, 3
),
former_views as (
    select m.qid, m.project, p.period_start, sum(p.views) as views_former_titles
    from {{ ref('stg_title_moves') }} m
    join {{ ref('silver_pageviews_monthly') }} p
      on p.project = m.project and p.article = m.former_title and p.period_start <= m.last_month_as_article
    where m.status = 'date_bounded'
    group by 1, 2, 3
),
article_views as (
    select qid, series_title, cell, project, lang, period_start, views as views_article
    from {{ ref('gold_entity_attention_monthly') }}
),
keys as (
    select qid, project, period_start from article_views
    union
    select qid, project, period_start from redirect_views
    union
    select qid, project, period_start from former_views
)
select k.qid, t.series_title, t.cell, k.project, t.lang, k.period_start,
       coalesce(a.views_article, 0)       as views_article,
       coalesce(r.views_redirects, 0)     as views_redirects,
       coalesce(f.views_former_titles, 0) as views_former_titles,
       coalesce(a.views_article, 0) + coalesce(r.views_redirects, 0) + coalesce(f.views_former_titles, 0) as views_total,
       coalesce(r.redirects_with_views, 0) as redirects_with_views,
       current_timestamp as built_at
from keys k
join {{ ref('stg_panel_targets') }} t on t.qid = k.qid and t.project = k.project
left join article_views a on a.qid = k.qid and a.project = k.project and a.period_start = k.period_start
left join redirect_views r on r.qid = k.qid and r.project = k.project and r.period_start = k.period_start
left join former_views f on f.qid = k.qid and f.project = k.project and f.period_start = k.period_start
