-- Grain: series. Persistence of monthly attention, complete years only.
--   abs  : x_t = ln(views summed over all editions)
--   rel  : x_t = ln(views / edition total pageviews x 1e6), summed over the series'
--          fixed-basket editions (views in every year): attention relative to the
--          platform, so a platform-wide fall in pageviews is not read as lost interest.
--   *_2024 : same, window ending 2024 (2025 has a bot-reclassification break, Mar-Aug 2025).
-- See docs/research/attention_measures.md.
{%- set y0 = var('measure_start_year') %}{% set y1 = var('measure_end_year') %}
with base as (
    select * from {{ ref('gold_entity_attention_total_monthly') }}
    where year(period_start) between {{ y0 }} and {{ y1 }}
),
names as (select qid, any_value(series_title) as series_title, any_value(cell) as cell from base group by qid),
abs_src as (
    select qid, period_start, ln(sum(views_total)) as x from base group by qid, period_start having sum(views_total) > 0
),
abs_src_24 as (select * from abs_src where year(period_start) <= 2024),
basket as (
    select qid, project from (
        select qid, project, year(period_start) as yr from base group by 1, 2, 3 having sum(views_total) > 0
    ) group by qid, project having count(*) = {{ y1 - y0 + 1 }}
),
-- the relative basket also needs the edition total in EVERY month, so the
-- composition of numerator and denominator never changes within the window
totals_complete as (
    select project from {{ ref('silver_edition_totals_monthly') }}
    where year(period_start) between {{ y0 }} and {{ y1 }} and edition_views > 0
    group by project having count(distinct period_start) = {{ (y1 - y0 + 1) * 12 }}
),
rel_basket as (select k.* from basket k join totals_complete t on t.project = k.project),
-- numerator: the series' views in its relative-basket editions; denominator: the
-- platform total of ALL those editions in every month, also in a month where the
-- series had no recorded views in one of them (the API omits such months).
rel_num as (
    select b.qid, b.period_start, sum(b.views_total) as v
    from base b join rel_basket k on k.qid = b.qid and k.project = b.project
    group by b.qid, b.period_start
),
rel_den as (
    select k.qid, e.period_start, sum(e.edition_views) as t
    from rel_basket k
    join {{ ref('silver_edition_totals_monthly') }} e on e.project = k.project
    where year(e.period_start) between {{ y0 }} and {{ y1 }}
    group by k.qid, e.period_start
),
rel_src as (
    select n.qid, n.period_start, ln(1e6 * n.v::double / d.t) as x
    from rel_num n join rel_den d on d.qid = n.qid and d.period_start = n.period_start
    where n.v > 0 and d.t > 0
),
rel_src_24 as (select * from rel_src where year(period_start) <= 2024),
{{ persistence_stats('abs_src', 'p_abs') }},
{{ persistence_stats('abs_src_24', 'p_abs24') }},
{{ persistence_stats('rel_src', 'p_rel') }},
{{ persistence_stats('rel_src_24', 'p_rel24') }},
level as (
    select qid,
           sum(case when year(period_start) = {{ y1 }} then views_total end)::double
             / nullif(sum(case when year(period_start) = {{ y0 }} then views_total end), 0) as ratio_last_first_year,
           sum(case when year(period_start) = 2024 then views_total end)::double
             / nullif(sum(case when year(period_start) = {{ y0 }} then views_total end), 0) as ratio_2024_first_year
    from base group by qid
),
shares as (
    select qid, project, year, views::double / sum(views) over (partition by qid, year) as share
    from (select qid, project, year(period_start) as year, sum(views_total) as views from base
          where year(period_start) in ({{ y0 }}, {{ y1 }}) group by 1, 2, 3 having sum(views_total) > 0)
),
paired as (
    select coalesce(a.qid, b.qid) as qid, coalesce(a.share, 0) as s0, coalesce(b.share, 0) as s1
    from (select * from shares where year = {{ y0 }}) a
    full join (select * from shares where year = {{ y1 }}) b on a.qid = b.qid and a.project = b.project
),
stab as (select qid, corr(s0, s1) as share_corr_first_last from paired group by qid)
select n.qid, n.series_title, n.cell,
       try_cast(regexp_extract(n.series_title, '\((\d{4})\)\s*$', 1) as integer) as first_broadcast_year,
       a.months,
       a.trend      as trend_growth_per_year,
       a.rho        as rho_detrended,
       a.rho_seas   as rho_seasonal,
       case when a.rho_seas > 0 and a.rho_seas < 1 then ln(0.5) / ln(a.rho_seas) end as half_life_months,
       a24.trend    as trend_growth_2016_2024,
       r.trend      as trend_relative,
       r24.trend    as trend_relative_2016_2024,
       r.rho_seas   as rho_relative_seasonal,
       r.months     as months_relative,
       l.ratio_last_first_year, l.ratio_2024_first_year, s.share_corr_first_last
from names n
join p_abs a on a.qid = n.qid
left join p_abs24 a24 on a24.qid = n.qid
left join p_rel r on r.qid = n.qid
left join p_rel24 r24 on r24.qid = n.qid
left join level l on l.qid = n.qid
left join stab s on s.qid = n.qid
