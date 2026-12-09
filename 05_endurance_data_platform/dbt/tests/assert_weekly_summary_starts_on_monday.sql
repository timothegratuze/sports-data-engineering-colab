-- Chaque semaine de la synthèse commence un lundi, y compris la première semaine incomplète.

select
    iso_week,
    week_start
from {{ ref('mart_weekly_summary') }}
where isodow(week_start) != 1
