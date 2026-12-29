{# Warns with the number of dimension rows that are newer than the OpenAlex snapshot, so their
   snapshot attributes are null. It is expected to find some, so it never fails the build. #}
{% test all_from_snapshot(model) %}
    {{ config(severity='warn') }}

    select *
    from {{ model }}
    where not from_snapshot
{% endtest %}
