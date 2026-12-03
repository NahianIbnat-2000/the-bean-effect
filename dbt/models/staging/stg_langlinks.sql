select
    src_lang,
    src_title_slug as src_title,
    code  as target_lang,
    name  as target_lang_name,
    key   as target_key,
    title as target_title,
    _bronze_partition,
    cast(_extracted_at as timestamptz) as _extracted_at
from {{ read_staging(var("data_root") ~ '/staging/wikipedia_rest/langlinks/*.parquet',
     "null::varchar as src_lang, null::varchar as src_title_slug, null::varchar as code, null::varchar as name, null::varchar as key, null::varchar as title, null::varchar as _bronze_partition, null::varchar as _extracted_at") }}
