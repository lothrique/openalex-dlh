{# Fails for every combination of `columns` found more than once. dbt's built-in `unique` test
   takes a single column. #}
{% test unique_combination(model, columns) %}
    select {{ columns | join(', ') }}
    from {{ model }}
    group by {{ columns | join(', ') }}
    having count(*) > 1
{% endtest %}
