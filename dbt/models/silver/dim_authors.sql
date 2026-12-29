-- One row per author of our works. Reads bronze because work_authorships carries neither the
-- name nor the ORCID. Each author id has a single name and at most one ORCID in the data;
-- max() only picks it up.
select
    {{ short_id('a.author.id') }} as author_id,
    max(a.author.display_name) as author_name,
    max(a.author.orcid) as orcid,
    -- Works in our slice, not the author's total in OpenAlex
    count(distinct w.id) as slice_works_count
from {{ source('bronze', 'works') }} as w
cross join unnest(w.authorships) as a(
    author_position,
    author,
    institutions,
    countries,
    is_corresponding,
    contributor_roles,
    acted_on_behalf_of,
    raw_author_name,
    raw_affiliation_strings,
    affiliations,
    raw_orcid
)
where a.author.id is not null
group by 1
