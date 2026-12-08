-- TSB du jour = CTL - ATL de la veille (tolérance de 0,15 liée aux arrondis à 0,1).

with pmc as (

    select
        date_day,
        tsb,
        lag(ctl) over (order by date_day) as prev_ctl,
        lag(atl) over (order by date_day) as prev_atl
    from {{ ref('fct_daily_training_load') }}

)

select *
from pmc
where
    prev_ctl is not null
    and abs(tsb - (prev_ctl - prev_atl)) > 0.15
