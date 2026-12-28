-- One row per institution of an authorship. Authorships without an institution have no row,
-- and authorships without an author id are left out, as in work_authorships.
-- Name, country and type come from the work itself, because some institution ids are newer than
-- the snapshot that dim_institutions is built from.
select
    {{ short_id('w.id') }} as work_id,
    a.author_order,
    {{ short_id('i.id') }} as institution_id,
    {{ short_id('a.author.id') }} as author_id,
    i.display_name as institution_name,
    i.country_code,
    i.type as institution_type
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
cross join unnest(a.institutions) as i(id, display_name, ror, country_code, type, lineage)
where a.author.id is not null
