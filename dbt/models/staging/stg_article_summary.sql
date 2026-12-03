select
    requested_title,
    title,
    canonical,
    wikibase_item,
    pageid,
    type,
    lang,
    _bronze_partition,
    _source_sha256,
    cast(_extracted_at as timestamptz) as _extracted_at,
    _request_url
from {{ read_staging(var("data_root") ~ '/staging/wikipedia_rest/summary/*.parquet',
     "null::varchar as requested_title, null::varchar as title, null::varchar as canonical, null::varchar as wikibase_item, null::bigint as pageid, null::varchar as type, null::varchar as lang, null::varchar as _bronze_partition, null::varchar as _source_sha256, null::varchar as _extracted_at, null::varchar as _request_url") }}
