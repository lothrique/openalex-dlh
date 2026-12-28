-- One row per work.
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
    cardinality(referenced_works) as referenced_works_count
from {{ source('bronze', 'works') }}
