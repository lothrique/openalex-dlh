-- One row per pair of authors who share works.
-- Only works with few authors count: a work with 100 authors alone gives 4,950 pairs, and being
-- on the same long list says little about working together.
{% set max_authors = 10 %}
{% set min_shared_works = 3 %}

with authors_on_work as (
    -- distinct: an author can be listed twice on a work, which must not count twice
    select distinct
        a.work_id,
        a.author_id,
        w.publication_year
    from {{ ref('work_authorships') }} as a
    inner join {{ ref('works') }} as w on w.work_id = a.work_id
    where w.authors_count <= {{ max_authors }}
),

pairs as (
    select
        a.author_id as author_id_1,
        b.author_id as author_id_2,
        count(*) as shared_works_count,
        min(a.publication_year) as first_year,
        max(a.publication_year) as last_year
    from authors_on_work as a
    -- "<" keeps one row per pair and stops an author pairing with themselves
    inner join authors_on_work as b on b.work_id = a.work_id and a.author_id < b.author_id
    group by 1, 2
    having count(*) >= {{ min_shared_works }}
)

select
    pairs.author_id_1,
    first_author.author_name as author_name_1,
    pairs.author_id_2,
    second_author.author_name as author_name_2,
    pairs.shared_works_count,
    pairs.first_year,
    pairs.last_year
from pairs
left join {{ ref('dim_authors') }} as first_author on first_author.author_id = pairs.author_id_1
left join {{ ref('dim_authors') }} as second_author on second_author.author_id = pairs.author_id_2
