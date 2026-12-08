-- Séances (sans nom libre : aucune donnée textuelle saisie par l'athlète)
select
    activity_id,
    activity_date,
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
from fct_activities
