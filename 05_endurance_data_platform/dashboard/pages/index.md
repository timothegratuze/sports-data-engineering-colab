---
title: Plateforme de données d'endurance
---

<Alert status="info">
Données <b>synthétiques</b> (mode démo du pipeline) : deux saisons d'entraînement multi-sports générées avec des défauts de qualité volontaires.
Les vraies données COROS / Strava passent par le même pipeline, en local uniquement.
</Alert>

Pipeline : export Strava / cache COROS → **Dagster** (ingestion, orchestration, contrôles) → **DuckDB** → **dbt** (staging, intermediate, marts, tests) → ce dashboard **Evidence**, reconstruit et publié par la CI à chaque push.

```sql kpis
select
    count(*) as seances,
    round(sum(moving_time_min) / 60.0, 0) as heures,
    round(sum(distance_km), 0) as km,
    round(sum(elevation_gain_m), 0) as d_plus
from endurance.activities
```

```sql last_pmc
select ctl, atl, tsb, acwr, acwr_zone, date_day
from endurance.pmc
order by date_day desc
limit 1
```

<Grid cols=4>
  <BigValue data={kpis} value=seances title="Séances" />
  <BigValue data={kpis} value=heures title="Heures d'entraînement" />
  <BigValue data={kpis} value=km title="Kilomètres" fmt="#,##0" />
  <BigValue data={kpis} value=d_plus title="Dénivelé positif (m)" fmt="#,##0" />
</Grid>

<Grid cols=3>
  <BigValue data={last_pmc} value=ctl title="Forme (CTL) — dernier jour" />
  <BigValue data={last_pmc} value=tsb title="Fraîcheur (TSB)" />
  <BigValue data={last_pmc} value=acwr_zone title="Zone ACWR" />
</Grid>

## Volume hebdomadaire par sport

```sql weekly_volume
select week_start, running_km as "Course", trail_km as "Trail", cycling_km as "Vélo"
from endurance.weekly
order by week_start
```

<BarChart
  data={weekly_volume}
  x=week_start
  y={["Course", "Trail", "Vélo"]}
  type=stacked
  yAxisTitle="km"
/>

## Répartition par sport

```sql by_sport
select
    sport_type as sport,
    count(*) as seances,
    round(sum(distance_km), 0) as km,
    round(sum(moving_time_min) / 60.0, 0) as heures,
    round(sum(session_load), 0) as charge
from endurance.activities
group by sport_type
order by charge desc
```

<DataTable data={by_sport} />

Pages : [charge d'entraînement](/charge) · [récupération](/recuperation) · [qualité des données](/qualite)
