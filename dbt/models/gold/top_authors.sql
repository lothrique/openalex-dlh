-- The authors with the most works in our data, one row per author.
{% set top_n = 100 %}

with ranked as (
    select
        -- A table has no row order, so the rank is a column. author_id breaks ties the same way
        -- on every run.
        row_number() over (order by slice_works_count desc, author_id) as author_rank,
        author_id,
        author_name,
        orcid,
        slice_works_count
    from {{ ref('dim_authors') }}
)

select *
from ranked
where author_rank <= {{ top_n }}
