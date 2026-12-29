-- work_authorships.country_codes is an array, which the built-in relationships test cannot check.
select
    u.country_code,
    count(*) as authorships
from {{ ref('work_authorships') }} as a
cross join unnest(a.country_codes) as u(country_code)
left join {{ ref('dim_countries') }} as c on c.country_code = u.country_code
where c.country_code is null
group by u.country_code
