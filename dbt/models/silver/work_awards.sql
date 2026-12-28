-- One row per award listed on a work.
select
    {{ short_id('w.id') }} as work_id,
    {{ short_id('a.id') }} as award_id,
    {{ short_id('a.funder_id') }} as funder_id,
    a.funder_display_name as funder_name,
    a.funder_award_id as award_number,
    a.display_name as award_name
from {{ source('bronze', 'works') }} as w
cross join unnest(w.awards) as a(
    id, display_name, funder_award_id, funder_id, funder_display_name, doi
)
