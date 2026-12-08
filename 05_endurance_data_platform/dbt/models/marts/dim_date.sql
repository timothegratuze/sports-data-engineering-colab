-- Calendrier continu couvrant toutes les activités et toutes les nuits mesurées.
-- Colonne vertébrale des marts quotidiens : les jours de repos existent (à 0) au lieu de disparaître.

with bounds as (

    select
        least(
            (select min(activity_date) from {{ ref('stg_activities') }}),
            coalesce((select min(date_day) from {{ ref('stg_wellness') }}), date '9999-12-31')
        ) as min_day,
        greatest(
            (select max(activity_date) from {{ ref('stg_activities') }}),
            coalesce((select max(date_day) from {{ ref('stg_wellness') }}), date '0001-01-01')
        ) as max_day

),

calendar as (

    select cast(unnest(generate_series(min_day, max_day, interval 1 day)) as date) as date_day
    from bounds

)

select
    date_day,
    year(date_day) as calendar_year,
    month(date_day) as calendar_month,
    strftime(date_day, '%Y-%m') as year_month,
    cast(date_trunc('week', date_day) as date) as week_start,
    isoyear(date_day) || '-W' || lpad(cast(week(date_day) as varchar), 2, '0') as iso_week,
    isodow(date_day) as day_of_week,
    case isodow(date_day)
        when 1 then 'lundi' when 2 then 'mardi' when 3 then 'mercredi' when 4 then 'jeudi'
        when 5 then 'vendredi' when 6 then 'samedi' else 'dimanche'
    end as day_name,
    isodow(date_day) in (6, 7) as is_weekend
from calendar
