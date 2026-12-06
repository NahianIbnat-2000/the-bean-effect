-- Verified former titles from the move log (title-history amendment 2).
{%- set path = env_var("BEAN_REPO_ROOT", ".") ~ "/research/corpus/title_moves.csv" -%}
{%- set n = 1 -%}
{%- if execute -%}{%- set n = run_query("select count(*) from glob('" ~ path ~ "')").columns[0].values()[0] -%}{%- endif %}
{% if n > 0 %}
select qid, project, replace(old, ' ', '_') as former_title, replace(new, ' ', '_') as moved_to,
       cast(moved_at as timestamp) as moved_at,
       date_trunc('month', cast(moved_at as timestamp))::date as last_month_as_article,
       status
from read_csv('{{ path }}', header = true, all_varchar = true)
{% else %}
select null::varchar as qid, null::varchar as project, null::varchar as former_title, null::varchar as moved_to,
       null::timestamp as moved_at, null::date as last_month_as_article, null::varchar as status where false
{% endif %}
