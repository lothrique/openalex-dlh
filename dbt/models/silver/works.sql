-- One row per work.
-- Incremental: a run merges only the works loaded into bronze since the last run. The table is not
-- replaced, so old snapshots pile up: the hooks expire all but the current one. Trino refuses a
-- threshold under 7 days unless the session property is lowered first.
{{
    config(
        materialized='incremental',
        incremental_strategy='merge',
        unique_key='work_id',
        post_hook=[
            "set session iceberg.expire_snapshots_min_retention = '0s'",
            "alter table {{ this }} execute expire_snapshots(retention_threshold => '0s')",
        ],
    )
}}

select
    {{ short_id('id') }} as work_id,
    doi,
    display_name as title,
    cast(publication_date as date) as publication_date,
    publication_year,
    cited_by_count,
    {{ short_id('primary_topic.id') }} as topic_id,
    {{ short_id('primary_topic.subfield.id') }} as subfield_id,
    {{ short_id('primary_topic.field.id') }} as field_id,
    {{ short_id('primary_topic.domain.id') }} as domain_id,
    primary_topic.score as topic_score,
    -- Every listed author, including the ones without an id that work_authorships leaves out
    cardinality(authorships) as authors_count,
    cardinality(referenced_works) as referenced_works_count,
    -- When the load that last wrote this work ran. NULL for loads from before the column existed.
    loaded_at
from {{ source('bronze', 'works') }}
{% if is_incremental() %}
-- coalesce: while every stamp is NULL, max() is NULL and "> NULL" would select nothing, forever
where loaded_at > (
    select coalesce(max(loaded_at), timestamp '1970-01-01 00:00:00 UTC')
    from {{ this }}
)
{% endif %}
