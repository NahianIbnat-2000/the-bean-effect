-- Grain: cell. Descriptive cell means of the series-level measures (cells hold
-- 1 to 6 series, so these are descriptions, not estimates of a population).
{%- set y0 = var('measure_start_year') %}{% set y1 = var('measure_end_year') %}
with c as (
    select qid, cell,
           avg(n_eff_entropy) as n_eff_entropy, avg(hhi) as hhi, avg(share_en) as share_en,
           avg(n_editions) as n_editions, avg(n_eff_intensity) as n_eff_intensity, avg(en_overrep) as en_overrep,
           max(case when year = {{ y0 }} then n_eff_entropy end) as n_eff_first,
           max(case when year = {{ y1 }} then n_eff_entropy end) as n_eff_last,
           max(case when year = {{ y0 }} then n_eff_entropy_fixed end) as n_eff_fixed_first,
           max(case when year = {{ y1 }} then n_eff_entropy_fixed end) as n_eff_fixed_last
    from {{ ref('gold_concentration_yearly') }} group by qid, cell
)
select c.cell, count(*) as n_series,
       avg(c.n_editions) as mean_editions, avg(c.n_eff_entropy) as mean_n_eff_entropy,
       avg(c.hhi) as mean_hhi, avg(c.share_en) as mean_share_en,
       avg(c.n_eff_intensity) as mean_n_eff_intensity, avg(c.en_overrep) as mean_en_overrep,
       avg(c.n_eff_last - c.n_eff_first) as mean_change_n_eff,
       avg(c.n_eff_fixed_last - c.n_eff_fixed_first) as mean_change_n_eff_fixed,
       avg(p.trend_growth_per_year) as mean_trend_growth, avg(p.trend_relative) as mean_trend_relative,
       avg(p.trend_relative_2016_2024) as mean_trend_relative_2016_2024, avg(p.rho_seasonal) as mean_rho_seasonal,
       avg(p.ratio_last_first_year) as mean_ratio_last_first, avg(p.share_corr_first_last) as mean_share_corr
from c join {{ ref('gold_persistence') }} p on p.qid = c.qid
group by c.cell
