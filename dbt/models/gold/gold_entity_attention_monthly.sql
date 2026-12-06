-- Grain: series (QID) x Wikipedia edition x month. User-agent pageviews (requests, not people).
-- Months the API did not report are absent, not zero.
select t.qid, t.series_title, t.cell, t.project, t.lang, t.article,
       p.period_start, p.views, p._bronze_partition
from {{ ref('stg_panel_targets') }} t
join {{ ref('silver_pageviews_monthly') }} p
  on p.project = t.project and p.article = t.article
