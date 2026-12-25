-- One row per country. Works refer to countries by the two-letter code, so that is the key.
select
    country_code,
    display_name as country_name,
    continent.display_name as continent_name,
    is_global_south,
    updated_date
from {{ source('bronze', 'countries') }}
