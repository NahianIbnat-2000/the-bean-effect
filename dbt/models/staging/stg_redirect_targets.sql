-- Included redirects (former titles, alternative names) per panel article.
-- A redirect excluded by the review is re-included when the move log shows it
-- is a former title of the article (title-history amendment 2).
{%- set path = env_var("BEAN_REPO_ROOT", ".") ~ "/research/corpus/redirect_targets.csv" -%}
{%- set n = 1 -%}
{%- if execute -%}{%- set n = run_query("select count(*) from glob('" ~ path ~ "')").columns[0].values()[0] -%}{%- endif %}
{% if n > 0 %}
select r.qid, r.project, replace(r.target_article, ' ', '_') as target_article, replace(r.redirect, ' ', '_') as redirect
from read_csv('{{ path }}', header = true, all_varchar = true) r
where r.included = 'True'
   or exists (select 1 from {{ ref('stg_title_moves') }} m
              where m.status = 'override_excluded_redirect' and m.qid = r.qid and m.project = r.project
                and m.former_title = replace(r.redirect, ' ', '_'))
{% else %}
select null::varchar as qid, null::varchar as project, null::varchar as target_article,
       null::varchar as redirect where false
{% endif %}
