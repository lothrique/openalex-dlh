-- One row per award listed on our works. An award id always comes with the same funder, number
-- and name; max() only picks them up.
select
    award_id,
    max(funder_id) as funder_id,
    max(award_number) as award_number,
    max(award_name) as award_name,
    count(distinct work_id) as slice_works_count
from {{ ref('work_awards') }}
group by award_id
