{#- Read staging Parquet if any files exist; otherwise return a typed empty
    relation so downstream models build (and row-count checks can flag it)
    instead of the whole DAG failing on a source that has not been ingested yet. -#}
{% macro read_staging(path, empty_columns) %}
  {%- if execute -%}
    {%- set n = run_query("select count(*) from glob('" ~ path ~ "')").columns[0].values()[0] -%}
  {%- else -%}
    {%- set n = 1 -%}
  {%- endif -%}
  {%- if n > 0 -%}
    read_parquet('{{ path }}', union_by_name = true)
  {%- else -%}
    (select {{ empty_columns }} where false)
  {%- endif -%}
{% endmacro %}
