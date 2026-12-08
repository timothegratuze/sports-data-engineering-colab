-- Performance Management Chart (grain : un jour du calendrier).
-- CTL (forme, 42 j) et ATL (fatigue, 7 j) sont des moyennes mobiles exponentielles de la charge quotidienne,
-- calculées jour après jour par récursion ; TSB (fraîcheur du jour) = CTL - ATL de la veille ;
-- ACWR = ATL / CTL, non calculé tant que la CTL est trop faible pour être significative.

with recursive daily_load as (

    select
        d.date_day,
        count(a.activity_id) as sessions,
        cast(coalesce(sum(a.session_load), 0) as double) as daily_load
    from {{ ref('dim_date') }} as d
    left join {{ ref('fct_activities') }} as a
        on d.date_day = a.activity_date
    group by d.date_day

),

first_day as (

    select min(date_day) as date_day
    from daily_load

),

pmc as (

    select
        d.date_day,
        d.sessions,
        d.daily_load,
        d.daily_load / {{ var('ctl_days') }} as ctl,
        d.daily_load / {{ var('atl_days') }} as atl,
        cast(0.0 as double) as tsb
    from daily_load as d
    inner join first_day as f on d.date_day = f.date_day

    union all

    select
        d.date_day,
        d.sessions,
        d.daily_load,
        p.ctl + (d.daily_load - p.ctl) / {{ var('ctl_days') }} as ctl,
        p.atl + (d.daily_load - p.atl) / {{ var('atl_days') }} as atl,
        p.ctl - p.atl as tsb
    from pmc as p
    inner join daily_load as d
        on cast(p.date_day + interval 1 day as date) = d.date_day

)

select
    date_day,
    sessions,
    round(daily_load, 1) as daily_load,
    round(ctl, 1) as ctl,
    round(atl, 1) as atl,
    round(tsb, 1) as tsb,
    case when ctl >= 10 then round(atl / ctl, 2) end as acwr,
    case
        when ctl < 10 then 'Historique insuffisant'
        when atl / ctl < 0.8 then 'Sous-charge'
        when atl / ctl <= 1.3 then 'Zone optimale'
        when atl / ctl <= 1.5 then 'Vigilance'
        else 'Risque de surcharge'
    end as acwr_zone
from pmc
