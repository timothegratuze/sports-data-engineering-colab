-- Table de faits des séances (grain : une ligne par séance et par source, clé activity_sk).
-- Incrémentale : seules les lignes d'un instantané plus récent que le dernier chargé sont fusionnées
-- (delete+insert sur activity_sk). Le post-hook purge ensuite les séances qui ont disparu de l'amont
-- (séance supprimée d'un nouvel export) : sans lui, elles resteraient comptées dans la charge et le PMC.

{{
    config(
        materialized='incremental',
        unique_key='activity_sk',
        incremental_strategy='delete+insert',
        on_schema_change='append_new_columns',
        post_hook="
            delete from {{ this }} as t
            where not exists (
                select 1 from {{ ref('int_session_load') }} as s
                where s.activity_sk = t.activity_sk
            )
        "
    )
}}

select
    s.activity_sk,
    s.activity_id,
    s.activity_ts,
    s.activity_date,
    s.activity_name,
    s.sport_type,
    s.distance_km,
    s.moving_time_min,
    s.elevation_gain_m,
    s.avg_hr,
    s.km_effort,
    s.session_load,
    s.load_method,
    s.source_system,
    s._ingested_at
from {{ ref('int_session_load') }} as s

{% if is_incremental() %}
    where s._ingested_at > (select coalesce(max(t._ingested_at), timestamp '1900-01-01') from {{ this }} as t)
{% endif %}
