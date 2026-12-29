-- One row per primary topic of our works, so a new topic appears on the next build. The names of
-- the topic, subfield, field and domain come from the works. The description comes from the
-- OpenAlex snapshot and is null for a topic newer than it (from_snapshot = false).
with used as (
    select
        {{ short_id('primary_topic.id') }} as topic_id,
        max(primary_topic.display_name) as topic_name,
        max({{ short_id('primary_topic.subfield.id') }}) as subfield_id,
        max(primary_topic.subfield.display_name) as subfield_name,
        max({{ short_id('primary_topic.field.id') }}) as field_id,
        max(primary_topic.field.display_name) as field_name,
        max({{ short_id('primary_topic.domain.id') }}) as domain_id,
        max(primary_topic.domain.display_name) as domain_name
    from {{ source('bronze', 'works') }}
    group by 1
),

snapshot as (
    select
        {{ short_id('id') }} as topic_id,
        description,
        updated_date
    from {{ source('bronze', 'topics') }}
)

select
    used.topic_id,
    used.topic_name,
    snapshot.description,
    used.subfield_id,
    used.subfield_name,
    used.field_id,
    used.field_name,
    used.domain_id,
    used.domain_name,
    snapshot.updated_date,
    snapshot.topic_id is not null as from_snapshot
from used
left join snapshot on snapshot.topic_id = used.topic_id
