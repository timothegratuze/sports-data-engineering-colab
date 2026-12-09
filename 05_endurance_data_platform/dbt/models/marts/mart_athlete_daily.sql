-- Vue quotidienne de l'athlète (grain : un jour du calendrier) : charge, récupération et alertes.
-- Les séances sont agrégées au jour AVANT la jointure avec les nuits : pas de fan-out
-- (une nuit n'est jamais comptée deux fois les jours à plusieurs séances).

with daily_activities as (

    select
        activity_date as date_day,
        count(*) as sessions,
        sum(distance_km) as distance_km,
        sum(elevation_gain_m) as elevation_gain_m,
        sum(moving_time_min) as moving_time_min,
        sum(km_effort) as km_effort,
        -- FC moyenne pondérée par la durée : 3 h de vélo pèsent plus qu'un footing de 20 min
        sum(avg_hr * moving_time_min)
        / nullif(sum(case when avg_hr is not null then moving_time_min end), 0) as workout_avg_hr,
        string_agg(distinct sport_type, ', ' order by sport_type) as sports
    from {{ ref('fct_activities') }}
    group by activity_date

),

joined as (

    select
        d.date_day,
        d.year_month,
        d.iso_week,
        d.week_start,
        d.day_name,
        d.is_weekend,
        coalesce(a.sessions, 0) as sessions,
        round(coalesce(a.distance_km, 0), 1) as distance_km,
        round(coalesce(a.elevation_gain_m, 0), 0) as elevation_gain_m,
        round(coalesce(a.moving_time_min, 0), 1) as moving_time_min,
        round(coalesce(a.km_effort, 0), 1) as km_effort,
        round(a.workout_avg_hr, 0) as workout_avg_hr,
        a.sports,
        p.daily_load,
        p.ctl,
        p.atl,
        p.tsb,
        p.acwr,
        p.acwr_zone,
        w.sleep_hours,
        w.deep_sleep_min,
        w.hrv_ms,
        w.resting_hr,
        w.sleep_score
    from {{ ref('dim_date') }} as d
    left join daily_activities as a on d.date_day = a.date_day
    left join {{ ref('fct_daily_training_load') }} as p on d.date_day = p.date_day
    left join {{ ref('fct_wellness_daily') }} as w on d.date_day = w.date_day

),

windowed as (

    select
        *,
        lag(km_effort) over (order by date_day) as km_effort_prev_day,
        round(sum(km_effort) over (order by date_day rows between 6 preceding and current row), 1) as km_effort_7d,
        round(avg(hrv_ms) over (order by date_day rows between 6 preceding and current row), 1) as hrv_7d_avg
    from joined

)

select
    *,
    case
        when hrv_ms < hrv_7d_avg - 6 and km_effort_7d >= 50 then 'HRV en baisse + grosse charge 7 j'
        when sleep_hours < 6 then 'Dette de sommeil (< 6 h)'
    end as fatigue_alert
from windowed
