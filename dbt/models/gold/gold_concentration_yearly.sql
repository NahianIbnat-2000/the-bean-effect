-- Grain: series x calendar year. Concentration of attention across Wikipedia
-- language editions, from total views (article + included redirects).
-- Two bases:
--   all editions  : editions with views > 0 in that year (coverage can grow)
--   fixed basket  : editions with views > 0 in EVERY year of the window, so a
--                   change over time is not caused by new articles appearing
-- Editions are not countries; pageviews are requests, not people.
{%- set y0 = var('measure_start_year') %}{% set y1 = var('measure_end_year') %}
with edition_year as (
    select qid, series_title, cell, project, year(period_start) as year, sum(views_total) as views
    from {{ ref('gold_entity_attention_total_monthly') }}
    where year(period_start) between {{ y0 }} and {{ y1 }}
    group by qid, series_title, cell, project, year(period_start)
    having sum(views_total) > 0
),
basket as (
    select qid, project from edition_year group by qid, project
    having count(distinct year) = {{ y1 - y0 + 1 }}
),
s as (
    select e.*, e.views::double / sum(e.views) over (partition by e.qid, e.year) as share,
           b.project is not null as in_basket
    from edition_year e left join basket b on b.qid = e.qid and b.project = e.project
),
sf as (
    select qid, year, views::double / sum(views) over (partition by qid, year) as share
    from s where in_basket
),
fixed as (
    select qid, year, count(*) as n_editions_fixed,
           exp(-sum(share * ln(share))) as n_eff_entropy_fixed,
           sum(share * share) as hhi_fixed
    from sf group by qid, year
),
totals as (
    select project, year(period_start) as year, sum(edition_views) as edition_views
    from {{ ref('silver_edition_totals_monthly') }}
    where year(period_start) between {{ y0 }} and {{ y1 }}
    group by 1, 2
),
-- Intensity r_e = v_e / T_e: the series' share of the edition's own traffic.
-- Shares of r show whether the series is spread evenly RELATIVE TO EDITION SIZE,
-- so a large English edition does not by itself mean concentration.
intens as (
    select s.qid, s.year, s.project, s.views, t.edition_views,
           s.views::double / t.edition_views as r
    from s join totals t on t.project = s.project and t.year = s.year
    where t.edition_views > 0
),
intens_s as (
    select *, r / sum(r) over (partition by qid, year) as rs from intens
),
intensity as (
    select qid, year,
           exp(-sum(rs * ln(rs)))                                         as n_eff_intensity,
           max(case when project = 'en.wikipedia' then r end)
             / (sum(views)::double / sum(edition_views))                  as en_overrep
    from intens_s group by qid, year
),
allb as (
    select qid, series_title, cell, year,
           count(*)                                   as n_editions,
           sum(views)                                 as views_total,
           -sum(share * ln(share))                    as entropy,
           exp(-sum(share * ln(share)))               as n_eff_entropy,
           sum(share * share)                         as hhi,
           1 / sum(share * share)                     as n_eff_hhi,
           case when count(*) > 1 then -sum(share * ln(share)) / ln(count(*)) end as evenness,
           max(share)                                 as share_top,
           arg_max(project, share)                    as top_edition,
           coalesce(max(case when project = 'en.wikipedia' then share end), 0) as share_en
    from s group by qid, series_title, cell, year
)
select a.*, f.n_editions_fixed, f.n_eff_entropy_fixed, f.hhi_fixed,
       i.n_eff_intensity, i.en_overrep
from allb a
left join fixed f on f.qid = a.qid and f.year = a.year
left join intensity i on i.qid = a.qid and i.year = a.year
