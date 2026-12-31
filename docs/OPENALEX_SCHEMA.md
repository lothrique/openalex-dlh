# OpenAlex schema

The fields of the OpenAlex data this project loads, and their types.

## Reference tables (snapshot)

Source: `s3://openalex/data/parquet/<entity>/`, snapshot of 2026-10-14. Types are as Spark reads the Parquet files. Run `docker compose exec spark spark-submit extraction/inspect_snapshot.py` to print them again.

| Entity | Rows | Files | Parquet bytes |
|---|---|---|---|
| `topics` | 4,516 | 6 | 5,570,163 |
| `subfields` | 252 | 2 | 189,661 |
| `fields` | 26 | 1 | 19,253 |
| `countries` | 247 | 6 | 104,623 |
| `institutions` | 143,455 | 83 | 94,074,125 |
| `funders` | 41,799 | 89 | 11,224,635 |

Row counts matched each `manifest.json`, and `id` was unique in all six. The whole bucket was 101 MB after loading them (20 MB before, with 10,000 works in `bronze.works`).

`bronze` keeps every column as it arrives. The "Used in silver" column says which ones the models will select.

In the types below, `ref` is `struct<id: string, display_name: string>`.

### topics

| Column | Type | Used in silver |
|---|---|---|
| `id` | string | yes (key) |
| `display_name` | string | yes |
| `description` | string | yes |
| `subfield` | ref | yes |
| `field` | ref | yes |
| `domain` | ref | yes |
| `updated_date` | timestamp | yes |
| `keywords` | array of struct<id, display_name, score: double> | no |
| `legacy_keywords` | string | no |
| `ids` | struct<openalex, wikipedia> | no |
| `siblings` | array of ref | no |
| `works_count`, `cited_by_count` | integer | no |
| `works_api_url` | string | no |
| `created_date` | timestamp | no |

### subfields

| Column | Type | Used in silver |
|---|---|---|
| `id` | string | yes (key) |
| `display_name` | string | yes |
| `description` | string | yes |
| `field` | ref | yes |
| `domain` | ref | yes |
| `updated_date` | timestamp | yes |
| `ids` | struct<openalex, wikidata, wikipedia> | no |
| `display_name_alternatives` | array of string | no |
| `topics`, `siblings` | array of ref | no |
| `works_count`, `cited_by_count` | integer | no |
| `works_api_url` | string | no |
| `created_date` | timestamp | no |

### fields

| Column | Type | Used in silver |
|---|---|---|
| `id` | string | yes (key) |
| `display_name` | string | yes |
| `description` | string | yes |
| `domain` | ref | yes |
| `updated_date` | timestamp | yes |
| `ids` | struct<openalex, wikidata, wikipedia> | no |
| `display_name_alternatives` | array of string | no |
| `subfields`, `siblings` | array of ref | no |
| `works_count`, `cited_by_count` | integer | no |
| `works_api_url` | string | no |
| `created_date` | timestamp | no |

### countries

| Column | Type | Used in silver |
|---|---|---|
| `id` | string | no (a URL ending in the country code) |
| `country_code` | string | yes (key: works refer to countries by this code) |
| `display_name` | string | yes |
| `continent` | ref | yes |
| `is_global_south` | boolean | yes |
| `updated_date` | timestamp | yes |
| `alpha_3`, `full_name`, `description` | string | no |
| `numeric`, `continent_id` | integer | no |
| `wikidata_url`, `wikipedia_url` | string | no |
| `display_name_alternatives` | array of string | no |
| `ids` | struct<openalex, iso, wikidata, wikipedia> | no |
| `works_count`, `cited_by_count` | long | no |
| `authors_api_url`, `institutions_api_url`, `works_api_url` | string | no |
| `created_date` | timestamp | no |

### institutions

All institutions in OpenAlex, not only those in our works. `silver.dim_institutions` keeps the ones that appear in `authorship_institutions` (15,852).

| Column | Type | Used in silver |
|---|---|---|
| `id` | string | yes (key: `authorships[].institutions[].id` is the same URL) |
| `ror`, `display_name`, `country_code`, `type` | string | yes (`country_code` joins to `countries`) |
| `lineage` | array of string | yes (parent institutions) |
| `geo` | struct<city, geonames_city_id, region, country_code, country, latitude, longitude> | yes |
| `updated_date` | timestamp | yes |
| `is_super_system` | boolean | no |
| `type_id`, `homepage_url`, `image_url`, `image_thumbnail_url`, `works_api_url`, `status` | string | no |
| `display_name_acronyms`, `display_name_alternatives` | array of string | no |
| `works_count`, `cited_by_count` | integer | no (count all of OpenAlex) |
| `ids` | struct<openalex, ror, grid, wikipedia, wikidata> | no |
| `roles` | array of struct<role, id, works_count> | no |
| `repositories` | array of struct<id, display_name, host_organization, host_organization_name, host_organization_lineage> | no |
| `topics` | array of struct<id, display_name, count, score, subfield, field, domain> | no |
| `topic_share` | array of struct<id, display_name, value, subfield, field, domain> | no |
| `associated_institutions` | array of struct<id, ror, display_name, country_code, type, relationship> | no |
| `counts_by_year` | array of struct<year, works_count, oa_works_count, cited_by_count> | no |
| `summary_stats` | struct<2yr_mean_citedness, h_index, i10_index> | no |
| `created_date` | timestamp | no |

### funders

| Column | Type | Used in silver |
|---|---|---|
| `id` | string | yes (key: `funders[].id` and `awards[].funder_id` in works are the same URL) |
| `display_name`, `country_code`, `description` | string | yes |
| `updated_date` | timestamp | yes |
| `alternate_titles` | array of string | no |
| `homepage_url`, `image_url`, `image_thumbnail_url` | string | no |
| `ids` | struct<openalex, ror, wikidata, crossref (long), doi> | no |
| `works_count`, `cited_by_count` | integer | no (count all of OpenAlex) |
| `awards_count` | long | no |
| `roles` | array of struct<role, id, works_count> | no |
| `counts_by_year` | array of struct<year, works_count, oa_works_count, cited_by_count> | no |
| `summary_stats` | struct<2yr_mean_citedness, h_index, i10_index> | no |
| `created_date` | timestamp | no |

## Works (API)

Pulled by `extraction/pull_works.py` with `select=` of the 12 fields below (`SELECT` in that file). The pages are stored as the API returned them: nothing is trimmed, so nested structures stay whole for the later steps that derive authors, institutions, funders and awards. Types are from the API's JSON, not from Parquet: the Spark schema is written explicitly in the bronze job. Sizes are averages per work on a sample of 100 works (uncompressed JSON), so approximate.

| Field | Type in JSON | About (bytes) | Used for |
|---|---|---|---|
| `id` | string (URL) | 34 | key; MERGE and dedup |
| `doi` | string or null | 43 | |
| `display_name` | string | 79 | title |
| `publication_year`, `publication_date` | integer, string (`YYYY-MM-DD`) | 16 | start date window |
| `cited_by_count` | integer | 3 | |
| `primary_topic` | object (`id`, topic, subfield, field, domain, `score`) | 391 | the only link from a work to the slice |
| `authorships` | array of objects (author, institutions, countries, raw affiliations) | 27,924 | `authors` and `institutions` are derived from it |
| `awards` | array of objects (funder, award id) | 3,886 | `awards` is derived from it |
| `is_authors_truncated` | boolean | 5 | drop works where it is true |
| `funders` | array of objects | 1,228 | |
| `referenced_works` | array of strings (work URLs) | 11,668 | citation edges |

**Measured on the 10,000-work pilot** (first topic batch, `bronze.works`): 1,662 bytes of Parquet per work (13 files, 16.6 MB), 2.2 KB per work as gzipped JSON. The first 200 works were much heavier (5.2 KB gzipped), because works with many authors, awards and references dominate, so sizes vary a lot between works.

**Compared with a snapshot part file** (`works`, one record, schema only): the 12 fields have the same nested structure. The differences to remember in silver:
- `publication_date` is a `date` in the snapshot and text in bronze: cast it.
- `cited_by_count` is `int` in the snapshot, `bigint` in bronze. `primary_topic.score` is `float` there, `double` here.
- `authorships` in bronze also has `contributor_roles`, `acted_on_behalf_of` and `author.type`, which the snapshot does not have yet. Field order differs, so always select columns by name.
- `awards[].doi` and `is_authors_truncated` exist only in the API data.

Not selected: `abstract_inverted_index` (rule), and the other 50 fields. The largest ones left out are `locations` (6,564), `concepts` (2,004), `topics` (1,182), `keywords` (1,125), `primary_location` (1,051) and `best_oa_location` (1,015). `authors_count` and `primary_topic.id` are filter-only.

### Things to remember
- **Ids are URLs** (`https://openalex.org/T10001`, `https://openalex.org/subfields/1908`), while the topic list in `PLAN.md` uses short ids (`T10001`). Silver has to make them match.
- **`works_count` and `cited_by_count` count all of OpenAlex**, not our slice. They are left out of silver so they are not mistaken for our numbers.
- **Child lists are not needed.** `topics` points to its subfield, field and domain, so the lists in the parent tables repeat the same links.
- **`numeric`** is also the name of a SQL type, so quote it if it is ever selected.
- **The snapshot is older than the API data.** It is from 2026-10-14 (newest institution created 2026-10-08), the works are current. On the 10,000 pilot works, 60 of 2,437 institution ids (2.5%) and 1 of 1,933 funder ids are not in the snapshot tables: they are newer ids (`I44052...`). So `dim_institutions` and `dim_funders` hold every id the works use and take the name (and for institutions the country and type) from the works when the snapshot has no row: `from_snapshot = false`. On the full data that is 503 of 15,852 institutions and 3 of 8,813 funders; a dbt test warns with the count.
- **Measured on the full pull** (2017-01-01 start, 24 topics): 876,094 works pulled, 876,095 rows in `bronze.works`, 545 MB of Parquet in 116 files (622 bytes per work: bigger files compress better than the pilot's 13 small ones), whole bucket 0.63 GB. Per-year counts equal the API's, except 2026 (+1).
- **Some works have no authors and some have future dates.** 12,355 works (1.4%) have an empty `authorships` list, so they give no authors rows. 44 works are dated 2027 (the latest is 2027-04-10): OpenAlex keeps the publisher's future dates, so do not assume `publication_date` is in the past.
- **2026 is inflated by repository uploads.** 237,471 works are dated 2026, against 94,598 for 2025. Zenodo (DOI prefix `10.5281`) alone has 108,250, against 13,117 in 2025; arXiv (`10.48550`) has 32,531. The most prolific "authors" are single people with over 1,000 Zenodo uploads and automated astronomy transient reports. Do not read either as research output. The work `type` is not selected, so they cannot be filtered by type without a new pull.
- **`MERGE` never deletes.** A work that leaves the slice (the API no longer returns it) stays in bronze: the table has 1 such stray 2026 row, left from the pilot. A periodic full re-pull cannot remove it either, so pruning needs an explicit step.
- **Updating many rows is heavy.** Re-loading 10,000 already-loaded works rewrites most of the 545 MB table. It ran out of memory with `local[*]` (12 tasks) and 4 GB, and passed with `local[4]` and 4 GB (`docker/spark/spark-defaults.conf`). Inserting is cheap, updating is not: plan for it in Phase 5.
- **`bronze.works.loaded_at` is ours, not OpenAlex's.** Each load stamps the rows it writes, so incremental models take only rows newer than the newest stamp they hold. A re-loaded work gets a new stamp even if nothing changed. Rows from before the column existed are NULL, so an incremental model picks those up only on a `--full-refresh`.
- **Trino and arrays:** `array[1]` fails on an empty array, use `element_at(array, 1)` (null if missing). `UNNEST` of an array of rows gives one column per field, so alias all of them, or `transform` the array to the one field you need first.
