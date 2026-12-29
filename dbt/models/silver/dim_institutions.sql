-- One row per institution in authorship_institutions. The attributes come from the OpenAlex
-- snapshot. Institutions newer than the snapshot keep the name, country and type that the works
-- carry, and have from_snapshot = false.
with used as (
    select
        institution_id,
        max(institution_name) as institution_name,
        max(country_code) as country_code,
        max(institution_type) as institution_type
    from {{ ref('authorship_institutions') }}
    group by institution_id
),

snapshot as (
    select
        {{ short_id('id') }} as institution_id,
        ror,
        display_name,
        country_code,
        type,
        lineage,
        geo,
        updated_date
    from {{ source('bronze', 'institutions') }}
)

select
    used.institution_id,
    coalesce(snapshot.display_name, used.institution_name) as institution_name,
    snapshot.ror,
    coalesce(snapshot.country_code, used.country_code) as country_code,
    coalesce(snapshot.type, used.institution_type) as institution_type,
    -- The institution itself and its parents
    transform(snapshot.lineage, x -> {{ short_id('x') }}) as lineage_ids,
    snapshot.geo.city as city,
    snapshot.geo.region as region,
    snapshot.geo.latitude as latitude,
    snapshot.geo.longitude as longitude,
    snapshot.updated_date,
    snapshot.institution_id is not null as from_snapshot
from used
left join snapshot on snapshot.institution_id = used.institution_id
