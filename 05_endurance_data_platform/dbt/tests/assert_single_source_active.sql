-- Le warehouse ne doit contenir qu'une seule source active à la fois
-- (jamais de mélange démo + réel, ni strava + coros sans rapprochement inter-sources).
{{ config(meta={'dagster': {'ref': {'name': 'fct_activities'}}}) }}

with sources as (

    select distinct source_system from {{ ref('fct_activities') }}
    union
    select distinct source_system from {{ ref('fct_wellness_daily') }}

)

select count(*) as active_sources
from sources
having count(*) > 1
