{% test dbt_utils_free_unique_combo(model, columns) %}
select {{ columns }}, count(*) as n
from {{ model }}
group by {{ columns }}
having count(*) > 1
{% endtest %}
