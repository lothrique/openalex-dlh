{# OpenAlex ids are URLs (https://openalex.org/W123). Keep the last part: W123. Null stays null. #}
{% macro short_id(column) -%}
    regexp_extract({{ column }}, '[^/]+$')
{%- endmacro %}
