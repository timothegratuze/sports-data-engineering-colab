-- Activités typées, dédoublonnées et classées par sport
-- (grain : une séance par source ; clé activity_sk = hash de source_system et activity_id).

with source as (

    select * from {{ source('raw', 'activities') }}

),

typed as (

    select
        activity_id,
        activity_ts,
        coalesce(nullif(trim(activity_name), ''), 'Sans titre') as activity_name,
        lower(trim(activity_type)) as activity_type_raw,
        distance_km,
        coalesce(moving_time_s, elapsed_time_s) / 60.0 as moving_time_min,
        greatest(coalesce(elevation_gain_m, 0.0), 0.0) as elevation_gain_m,
        -- FC hors bornes physiologiques = capteur défaillant : conservée à NULL plutôt que fausse
        case when avg_hr between 40 and 220 then avg_hr end as avg_hr,
        source_system,
        _row_number,
        _ingested_at
    from source
    where
        activity_id is not null
        and activity_ts is not null

),

deduplicated as (

    select *
    from typed
    qualify row_number() over (
        partition by source_system, activity_id
        order by _ingested_at desc, _row_number asc
    ) = 1

)

select
    md5(d.source_system || ':' || d.activity_id) as activity_sk,
    d.activity_id,
    d.activity_ts,
    cast(d.activity_ts as date) as activity_date,
    d.activity_name,
    case
        when m.sport_type = 'Running' and lower(d.activity_name) like '%trail%' then 'Trail'
        else coalesce(m.sport_type, 'Other')
    end as sport_type,
    round(d.distance_km, 2) as distance_km,
    round(d.moving_time_min, 2) as moving_time_min,
    round(d.elevation_gain_m, 1) as elevation_gain_m,
    round(d.avg_hr, 0) as avg_hr,
    round(d.distance_km + d.elevation_gain_m / 100.0, 2) as km_effort,
    d.source_system,
    d._ingested_at
from deduplicated as d
left join {{ ref('sport_mapping') }} as m
    on d.activity_type_raw = m.activity_type_raw
-- Séances vides (distance ou durée nulle) : erreurs de manipulation de la montre
where
    d.distance_km > 0
    and d.moving_time_min > 0
