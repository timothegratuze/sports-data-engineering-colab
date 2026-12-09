-- Mesures nocturnes bornées et dédoublonnées (grain : une ligne par date).
-- Une valeur physiologiquement impossible devient NULL : la nuit reste, la mesure fausse disparaît.

with source as (

    select * from {{ source('raw', 'wellness') }}

),

bounded as (

    select
        date as date_day,
        case when sleep_hours between 2 and 14 then round(sleep_hours, 2) end as sleep_hours,
        case when deep_sleep_min between 0 and 360 then round(deep_sleep_min, 0) end as deep_sleep_min,
        case when hrv_ms between 15 and 160 then round(hrv_ms, 1) end as hrv_ms,
        case when resting_hr between 32 and 100 then round(resting_hr, 0) end as resting_hr,
        case when sleep_score between 1 and 100 then round(sleep_score, 0) end as sleep_score,
        source_system,
        _row_number,
        _ingested_at
    from source
    where date is not null

)

select
    date_day,
    sleep_hours,
    deep_sleep_min,
    hrv_ms,
    resting_hr,
    sleep_score,
    source_system,
    _ingested_at
from bounded
qualify row_number() over (
    partition by source_system, date_day
    order by _ingested_at desc, _row_number asc
) = 1
