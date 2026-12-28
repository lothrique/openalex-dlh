-- Unnesting must keep exactly the authorships that have an author id: no more, no fewer.
with expected as (
    select sum(cardinality(filter(authorships, a -> a.author.id is not null))) as n
    from {{ source('bronze', 'works') }}
),

actual as (
    select count(*) as n
    from {{ ref('work_authorships') }}
)

select
    expected.n as expected_rows,
    actual.n as actual_rows
from expected
cross join actual
where expected.n <> actual.n
