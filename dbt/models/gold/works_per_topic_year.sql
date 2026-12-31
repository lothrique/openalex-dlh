-- One row per primary topic and publication year.
select
    w.topic_id,
    t.topic_name,
    t.field_name,
    w.publication_year,
    count(*) as works_count
from {{ ref('works') }} as w
left join {{ ref('dim_topics') }} as t on t.topic_id = w.topic_id
group by 1, 2, 3, 4
