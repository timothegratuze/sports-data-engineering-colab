---
title: Charge d'entraînement (PMC)
---

Le **Performance Management Chart** est calculé en SQL récursif dans le modèle dbt `fct_daily_training_load`
à partir de la charge TRIMP de chaque séance (`int_session_load`) :

- **CTL** (*chronic training load*, 42 jours) : niveau de forme ;
- **ATL** (*acute training load*, 7 jours) : fatigue récente ;
- **TSB** = CTL − ATL de la veille : fraîcheur du jour (négative = fatigue accumulée) ;
- **ACWR** = ATL / CTL : zone optimale entre 0,8 et 1,3, risque de surcharge au-delà de 1,5.

```sql pmc
select date_day, ctl as "CTL (forme)", atl as "ATL (fatigue)", tsb, acwr, daily_load
from endurance.pmc
order by date_day
```

## Forme et fatigue

<LineChart data={pmc} x=date_day y={["CTL (forme)", "ATL (fatigue)"]} yAxisTitle="charge" />

## Fraîcheur (TSB)

<AreaChart data={pmc} x=date_day y=tsb yAxisTitle="TSB" />

## Ratio charge aiguë / chronique (ACWR)

<LineChart data={pmc} x=date_day y=acwr yAxisTitle="ACWR">
  <ReferenceArea yMin=0.8 yMax=1.3 label="Zone optimale" color=positive />
  <ReferenceLine y=1.5 label="Seuil de surcharge" color=negative />
</LineChart>

```sql acwr_zones
select
    acwr_zone as zone,
    count(*) as jours,
    round(100.0 * count(*) / sum(count(*)) over (), 1) as pct_jours,
    round(avg(tsb), 1) as tsb_moyen
from endurance.pmc
group by acwr_zone
order by jours desc
```

<DataTable data={acwr_zones} />

## Semaines les plus chargées

```sql top_weeks
select iso_week, week_start, sessions as seances, hours as heures, distance_km as km, training_load as charge, end_of_week_tsb as tsb_fin_semaine
from endurance.weekly
order by training_load desc
limit 10
```

<DataTable data={top_weeks} />
