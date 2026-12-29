-- One row per funder listed on our works, as a funder or as the funder of an award. The
-- attributes come from the OpenAlex snapshot. Funders newer than the snapshot keep the name
-- from the works and have from_snapshot = false.
with listed as (
    select funder_id, funder_name from {{ ref('work_funders') }}
    union all
    select funder_id, funder_name from {{ ref('work_awards') }}
),

used as (
    select
        funder_id,
        max(funder_name) as funder_name
    from listed
    group by funder_id
),

snapshot as (
    select
        {{ short_id('id') }} as funder_id,
        display_name,
        country_code,
        description,
        updated_date
    from {{ source('bronze', 'funders') }}
)

select
    used.funder_id,
    coalesce(snapshot.display_name, used.funder_name) as funder_name,
    snapshot.country_code,
    snapshot.description,
    snapshot.updated_date,
    snapshot.funder_id is not null as from_snapshot
from used
left join snapshot on snapshot.funder_id = used.funder_id
