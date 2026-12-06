-- Corpus panel targets: one row per series (QID) and Wikipedia edition.
-- Empty until scripts/phase2_panel_targets.py has run.
{%- set path = env_var("BEAN_REPO_ROOT", ".") ~ "/research/corpus/panel_targets.csv" -%}
{%- set n = 1 -%}
{%- if execute -%}{%- set n = run_query("select count(*) from glob('" ~ path ~ "')").columns[0].values()[0] -%}{%- endif %}
{% if n > 0 %}
select qid, title as series_title, cell, project, lang, replace(article, ' ', '_') as article
from read_csv('{{ path }}', header = true, all_varchar = true)
{% else %}
select null::varchar as qid, null::varchar as series_title, null::varchar as cell, null::varchar as project,
       null::varchar as lang, null::varchar as article where false
{% endif %}
