-- Charge d'entraînement par séance (TRIMP de Banister normalisé).
-- FC moyenne disponible : TRIMP = durée × HRR × 0,64 × e^(1,92 × HRR) / 2,2, HRR = réserve cardiaque bornée.
-- FC absente : repli sur le km-effort (distance + D+/100) × 3,5, borné entre 5 et 400.

with activities as (

    select * from {{ ref('stg_activities') }}

),

heart_rate_reserve as (

    select
        *,
        -- Attention : dans DuckDB, greatest/least ignorent les NULL (greatest(NULL, 0.10) = 0.10).
        -- Sans ce CASE, une séance sans FC recevrait un faux TRIMP au lieu du repli km-effort.
        case
            when avg_hr is not null then
                least(
                    greatest(
                        (avg_hr - {{ var('hr_rest') }})
                        / greatest({{ var('hr_max') }} - {{ var('hr_rest') }}, 40),
                        0.10
                    ),
                    1.05
                )
        end as hr_reserve
    from activities

)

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
    round(hr_reserve, 3) as hr_reserve,
    round(
        coalesce(
            moving_time_min * hr_reserve * 0.64 * exp(1.92 * hr_reserve) / 2.2,
            least(greatest(km_effort * 3.5, 5.0), 400.0)
        ),
        1
    ) as session_load,
    case when avg_hr is null then 'km_effort' else 'trimp' end as load_method,
    source_system,
    _ingested_at
from heart_rate_reserve
