-- One row per funder, ranked by the works that name it.
with work_funder_pairs as (
    -- union (not union all) keeps one row per work and funder, whichever list named it
    select work_id, funder_id from {{ ref('work_funders') }}
    union
    select work_id, funder_id from {{ ref('work_awards') }}
),

works_per_funder as (
    select
        funder_id,
        count(*) as works_count
    from work_funder_pairs
    group by funder_id
),

awards_per_funder as (
    select
        funder_id,
        count(*) as awards_count
    from {{ ref('dim_awards') }}
    group by funder_id
)

select
    row_number() over (
        order by works_per_funder.works_count desc, d.funder_id
    ) as funder_rank,
    d.funder_id,
    d.funder_name,
    d.country_code,
    works_per_funder.works_count,
    coalesce(awards_per_funder.awards_count, 0) as awards_count
from {{ ref('dim_funders') }} as d
inner join works_per_funder on works_per_funder.funder_id = d.funder_id
left join awards_per_funder on awards_per_funder.funder_id = d.funder_id
