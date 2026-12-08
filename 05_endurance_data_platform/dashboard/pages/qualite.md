---
title: Qualité des données
---

Chaque run Dagster enchaîne des contrôles **bloquants** : contrat de colonnes des tables `raw` (Python),
tests dbt (unicité, non-nullité, valeurs acceptées, intégrité référentielle, bornes physiologiques,
absence de fan-out, cohérence du PMC) et tests unitaires dbt sur la logique TRIMP et de nettoyage.
Un contrôle en échec arrête le run avant la publication des marts.

[Documentation dbt et lineage des modèles](/dbt/index.html)

## Volumétrie et fraîcheur

```sql freshness
select
    (select count(*) from endurance.activities) as seances,
    (select count(*) from endurance.wellness) as nuits,
    (select count(*) from endurance.daily) as jours_calendrier,
    (select min(date_day) from endurance.daily) as premier_jour,
    (select max(date_day) from endurance.daily) as dernier_jour,
    (select max(_ingested_at) from endurance.activities) as derniere_ingestion
```

<Grid cols=3>
  <BigValue data={freshness} value=seances title="Séances (fct_activities)" />
  <BigValue data={freshness} value=nuits title="Nuits mesurées" />
  <BigValue data={freshness} value=jours_calendrier title="Jours du calendrier" />
</Grid>

<DataTable data={freshness} />

## Couverture des mesures

```sql coverage
select
    round(100.0 * count(hrv_ms) / count(*), 1) as pct_jours_avec_hrv,
    round(100.0 * count(sleep_hours) / count(*), 1) as pct_jours_avec_sommeil,
    count(*) - count(sleep_hours) as nuits_manquantes_ou_rejetees
from endurance.daily
```

<DataTable data={coverage} />

## Méthode de calcul de la charge

Une séance sans fréquence cardiaque n'a pas de TRIMP : sa charge est estimée à partir du km-effort (distance + D+/100).

```sql load_method
select load_method as methode, source_system as source, count(*) as seances, round(avg(session_load), 1) as charge_moyenne
from endurance.activities
group by 1, 2
order by 3 desc
```

<DataTable data={load_method} />
