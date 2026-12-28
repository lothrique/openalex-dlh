-- One row per funder listed on a work.
select
    {{ short_id('w.id') }} as work_id,
    {{ short_id('f.id') }} as funder_id,
    f.display_name as funder_name
from {{ source('bronze', 'works') }} as w
cross join unnest(w.funders) as f(id, display_name, ror)
