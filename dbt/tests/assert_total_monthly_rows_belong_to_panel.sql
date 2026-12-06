-- Referential integrity (C1): every Gold attention row is a panel (series, edition) pair.
select g.qid, g.project
from {{ ref('gold_entity_attention_total_monthly') }} g
left join {{ ref('stg_panel_targets') }} t on t.qid = g.qid and t.project = g.project
where t.qid is null
