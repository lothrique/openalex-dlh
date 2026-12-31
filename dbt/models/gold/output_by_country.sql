-- One row per country and publication year. A work counts once for each country among its
-- authors, however many authors are from there, so the rows add up to more than the works.
with work_countries as (
    select distinct
        a.work_id,
        c.country_code
    from {{ ref('work_authorships') }} as a
    cross join unnest(a.country_codes) as c(country_code)
)

select
    work_countries.country_code,
    d.country_name,
    d.continent_name,
    d.is_global_south,
    w.publication_year,
    count(*) as works_count
from work_countries
inner join {{ ref('works') }} as w on w.work_id = work_countries.work_id
left join {{ ref('dim_countries') }} as d on d.country_code = work_countries.country_code
group by 1, 2, 3, 4, 5
