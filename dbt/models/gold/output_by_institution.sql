-- One row per institution and publication year. A work counts once for each institution among
-- its authors. Counts are not rolled up to parent institutions.
with work_institutions as (
    select distinct
        work_id,
        institution_id
    from {{ ref('authorship_institutions') }}
)

select
    work_institutions.institution_id,
    d.institution_name,
    d.country_code,
    d.institution_type,
    w.publication_year,
    count(*) as works_count
from work_institutions
inner join {{ ref('works') }} as w on w.work_id = work_institutions.work_id
left join {{ ref('dim_institutions') }} as d
    on d.institution_id = work_institutions.institution_id
group by 1, 2, 3, 4, 5
