-- Le mart quotidien doit avoir exactement un jour par jour du calendrier
-- et conserver toutes les séances, ni plus (fan-out) ni moins (jointure perdue).
-- Test multi-modèles : rattaché explicitement à mart_athlete_daily pour Dagster (asset check).
{{ config(meta={'dagster': {'ref': {'name': 'mart_athlete_daily'}}}) }}

with checks as (

    select
        (select count(*) from {{ ref('mart_athlete_daily') }}) as mart_days,
        (select count(*) from {{ ref('dim_date') }}) as calendar_days,
        (select sum(sessions) from {{ ref('mart_athlete_daily') }}) as mart_sessions,
        (select count(*) from {{ ref('fct_activities') }}) as fact_sessions

)

select *
from checks
where
    mart_days != calendar_days
    or mart_sessions != fact_sessions
