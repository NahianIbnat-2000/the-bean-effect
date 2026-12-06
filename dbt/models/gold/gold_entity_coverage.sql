-- Per series: editions targeted vs with data, months observed, before and after adding redirects.
select t.qid, t.series_title, t.cell,
       count(distinct t.project)                                          as editions_targeted,
       count(distinct case when g.views_article > 0 then g.project end)   as editions_with_data,
       count(case when g.views_article > 0 then 1 end)                    as edition_months_observed,
       count(case when g.views_total > 0 then 1 end)                      as edition_months_with_redirects,
       coalesce(sum(g.views_article), 0)                                  as total_views,
       coalesce(sum(g.views_total), 0)                                    as total_views_with_redirects,
       coalesce(sum(g.views_former_titles), 0)                            as views_former_titles,
       (select max(_extracted_at) from {{ ref('silver_pageviews_monthly') }}) as data_as_of,
       current_timestamp                                                  as built_at
from {{ ref('stg_panel_targets') }} t
left join {{ ref('gold_entity_attention_total_monthly') }} g on g.qid = t.qid and g.project = t.project
group by 1, 2, 3
