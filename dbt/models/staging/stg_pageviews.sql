-- Staging view over Parquet produced by transformations/bronze_to_staging.py
select
    project,
    lang,
    article,
    granularity,
    cast(period_start as date)        as period_start,
    access,
    agent,
    cast(views as bigint)             as views,
    _bronze_partition,
    _source_sha256,
    _run_id,
    cast(_extracted_at as timestamptz) as _extracted_at
from {{ read_staging(var("data_root") ~ '/staging/wikimedia_pageviews/pageviews/*.parquet',
     "null::varchar as project, null::varchar as lang, null::varchar as article, null::varchar as granularity, null::date as period_start, null::varchar as access, null::varchar as agent, null::bigint as views, null::varchar as _bronze_partition, null::varchar as _source_sha256, null::varchar as _run_id, null::varchar as _extracted_at") }}
