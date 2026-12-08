---
title: Récupération (sommeil, HRV)
---

Les nuits (sommeil, HRV, FC de repos) sont jointes au calendrier dans `mart_athlete_daily`
**après** agrégation des séances au jour : aucune nuit n'est comptée deux fois les jours à plusieurs séances.

## HRV du lendemain selon la charge de la veille

```sql hrv_by_load
select
    case
        when km_effort_prev_day = 0 then '1. Repos'
        when km_effort_prev_day < 15 then '2. Légère (< 15 km-effort)'
        when km_effort_prev_day < 25 then '3. Modérée (15-25)'
        else '4. Grosse (≥ 25)'
    end as charge_veille,
    round(avg(hrv_ms), 1) as hrv_moyenne_ms,
    count(hrv_ms) as nuits
from endurance.daily
where hrv_ms is not null and km_effort_prev_day is not null
group by 1
order by 1
```

<BarChart data={hrv_by_load} x=charge_veille y=hrv_moyenne_ms yAxisTitle="HRV moyenne (ms)" />

<DataTable data={hrv_by_load} />

## Tendance HRV (moyenne glissante 7 jours)

```sql hrv_trend
select date_day, hrv_ms as "HRV du jour", hrv_7d_avg as "Moyenne 7 jours"
from endurance.daily
where hrv_ms is not null
order by date_day
```

<LineChart data={hrv_trend} x=date_day y={["HRV du jour", "Moyenne 7 jours"]} yAxisTitle="ms" />

## Alertes fatigue

Règle : HRV inférieure de plus de 6 ms à sa moyenne glissante avec plus de 50 km-effort sur 7 jours, ou nuit de moins de 6 h.

```sql alerts_by_type
select fatigue_alert as alerte, count(*) as jours
from endurance.daily
where fatigue_alert is not null
group by 1
order by 2 desc
```

<DataTable data={alerts_by_type} />

```sql recent_alerts
select date_day, fatigue_alert as alerte, hrv_ms, hrv_7d_avg, km_effort_7d, sleep_hours
from endurance.daily
where fatigue_alert is not null
order by date_day desc
limit 15
```

<DataTable data={recent_alerts} />
