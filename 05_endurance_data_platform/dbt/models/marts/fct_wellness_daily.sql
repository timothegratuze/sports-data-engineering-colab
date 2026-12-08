-- Table de faits des nuits (grain : une ligne par date mesurée).

select
    date_day,
    sleep_hours,
    deep_sleep_min,
    hrv_ms,
    resting_hr,
    sleep_score,
    source_system
from {{ ref('stg_wellness') }}
