-- One row per author on a work, in the order of the author list. An author can appear twice on
-- a work, so the key is (work_id, author_order), not (work_id, author_id).
-- Authorships without an author id are left out; author_order keeps the original place, so it
-- can have gaps.
-- The column list after `as a` follows the field order of bronze.works.authorships, which is
-- fixed by the Spark schema in extraction/works_schema.py.
select
    {{ short_id('w.id') }} as work_id,
    a.author_order,
    {{ short_id('a.author.id') }} as author_id,
    a.author_position,
    a.is_corresponding,
    a.raw_author_name,
    a.countries as country_codes
from {{ source('bronze', 'works') }} as w
cross join unnest(w.authorships) with ordinality as a(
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
    raw_orcid,
    author_order
)
where a.author.id is not null
