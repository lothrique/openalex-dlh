-- One row per publication year: how many authors a work has.
-- Works with an empty author list are left out: it means the data is missing, not zero authors.
select
    publication_year,
    count(*) as works_with_authors_count,
    round(avg(authors_count), 2) as avg_authors,
    -- approx_percentile: Trino's approximate median, cheap on large groups
    approx_percentile(authors_count, 0.5) as median_authors,
    max(authors_count) as max_authors
from {{ ref('works') }}
where authors_count > 0
group by publication_year
