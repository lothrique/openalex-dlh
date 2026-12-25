{# Use a model's custom schema as written (`silver`, `gold`). dbt's default would join it to
   the target schema (`silver_gold`), which only helps when several developers share a database. #}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
