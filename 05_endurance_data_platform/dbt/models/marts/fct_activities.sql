-- Table de faits des séances (grain : une ligne par séance, clé activity_sk).
-- Matérialisée en table complète : les sources sont des instantanés complets de quelques milliers
-- de lignes, donc la reconstruction complète est immédiate et garantit la prise en compte des
-- suppressions comme des changements de paramètres physiologiques (hr_rest, hr_max).

select
    activity_sk,
    activity_id,
    activity_ts,
    activity_date,
    activity_name,
    sport_type,
    distance_km,
    moving_time_min,
    elevation_gain_m,
    avg_hr,
    km_effort,
    session_load,
    load_method,
    source_system,
    _ingested_at
from {{ ref('int_session_load') }}
