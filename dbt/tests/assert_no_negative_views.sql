select * from {{ ref('silver_pageviews_monthly') }} where views < 0
