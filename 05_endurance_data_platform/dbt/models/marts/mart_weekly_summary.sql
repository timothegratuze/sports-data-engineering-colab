-- Synthèse hebdomadaire (grain : une semaine ISO) : volume par sport, charge, récupération, forme en fin de semaine.

with weekly_sport as (

    select
        d.iso_week,
        round(sum(case when a.sport_type = 'Running' then a.distance_km else 0 end), 1) as running_km,
        round(sum(case when a.sport_type = 'Trail' then a.distance_km else 0 end), 1) as trail_km,
        round(sum(case when a.sport_type = 'Cycling' then a.distance_km else 0 end), 1) as cycling_km
    from {{ ref('fct_activities') }} as a
    inner join {{ ref('dim_date') }} as d on a.activity_date = d.date_day
    group by d.iso_week

),

weekly as (

    select
        iso_week,
        min(date_day) as week_start,
        count(*) as days_in_week,
        sum(sessions) as sessions,
        round(sum(moving_time_min) / 60.0, 1) as hours,
        round(sum(distance_km), 1) as distance_km,
        round(sum(elevation_gain_m), 0) as elevation_gain_m,
        round(sum(daily_load), 0) as training_load,
        round(avg(hrv_ms), 1) as avg_hrv_ms,
        round(avg(sleep_hours), 2) as avg_sleep_hours,
        round(avg(resting_hr), 0) as avg_resting_hr,
        count(fatigue_alert) as fatigue_alert_days,
        arg_max(ctl, date_day) as end_of_week_ctl,
        arg_max(tsb, date_day) as end_of_week_tsb
    from {{ ref('mart_athlete_daily') }}
    group by iso_week

)

select
    w.*,
    coalesce(s.running_km, 0) as running_km,
    coalesce(s.trail_km, 0) as trail_km,
    coalesce(s.cycling_km, 0) as cycling_km
from weekly as w
left join weekly_sport as s on w.iso_week = s.iso_week
