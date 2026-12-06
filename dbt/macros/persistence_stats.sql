{#- Persistence statistics per qid from a relation/CTE `src` with columns
    (qid, period_start, x) where x = ln(attention). Produces a CTE named `name` with:
      trend      exp(12 b) - 1, b = OLS slope of x on t
      trend_seas same with month-of-year dummies (Frisch-Waugh: demean x and t by month)
      rho        OLS slope of e_t on e_{t-1}, e = residual of x on t
      rho_seas   same with e = residual of x on t and month dummies
    Lags count only when the previous month is present. -#}
{% macro persistence_stats(src, name) %}
{{ name }}_t as (
    select qid, period_start, x, year(period_start) * 12 + month(period_start) as t, month(period_start) as moy
    from {{ src }}
),
{{ name }}_m as (
    select *, x - avg(x) over (partition by qid, moy) as xd, t - avg(t) over (partition by qid, moy) as td
    from {{ name }}_t
),
{{ name }}_b as (
    select qid, regr_slope(x, t) as b_plain, regr_intercept(x, t) as a_plain,
           sum(xd * td) / sum(td * td) as b_seas
    from {{ name }}_m group by qid
),
{{ name }}_e as (
    select m.qid, m.t, m.x - (b.a_plain + b.b_plain * m.t) as e_plain, m.xd - b.b_seas * m.td as e_seas
    from {{ name }}_m m join {{ name }}_b b on b.qid = m.qid
),
{{ name }}_l as (
    select *, lag(e_plain) over w as ep1, lag(e_seas) over w as es1, lag(t) over w as t1
    from {{ name }}_e window w as (partition by qid order by t)
),
{{ name }} as (
    select l.qid, count(*) as months,
           exp(12 * any_value(b.b_plain)) - 1 as trend,
           exp(12 * any_value(b.b_seas)) - 1 as trend_seas,
           regr_slope(l.e_plain, l.ep1) filter (where l.t1 = l.t - 1) as rho,
           regr_slope(l.e_seas, l.es1) filter (where l.t1 = l.t - 1) as rho_seas
    from {{ name }}_l l join {{ name }}_b b on b.qid = l.qid
    group by l.qid
)
{% endmacro %}
