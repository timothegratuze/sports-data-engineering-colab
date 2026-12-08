# Projet 04 — Charge d'entraînement (PMC : CTL / ATL / TSB), data lake Parquet et DuckDB

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/timothegratuze/sports-data-engineering-colab/blob/main/04_training_load_duckdb/04_training_load_duckdb.ipynb)

Suivi de la charge d'entraînement (**Performance Management Chart, PMC**) sur deux saisons, calculé avec **DuckDB** directement sur un **data lake Parquet partitionné Hive**.

![Dashboard PMC projet 04](../docs/img/p04_pmc_dashboard.png)

---

## Architecture

```text
Source (démo 2 ans ou export Strava / COROS)
   │
   ▼
[1. Bronze]  Audit brut des séances
   │
   ▼
[2. Silver]  Calcul du session_load (TRIMP) + écriture data lake Parquet
             partitionné Hive : silver_lake/year=YYYY/sport_type=.../*.parquet
   │
   ▼
[3. Gold]    Requêtes SQL analytiques directement sur Parquet avec DuckDB
             (read_parquet, generate_series, WITH RECURSIVE, QUALIFY, PIVOT)
   │
   ▼
[4. Restitution] Dashboard PMC : fitness (CTL), fatigue (ATL), forme (TSB) & ACWR
```

---

## Points techniques

1. **Data lake Parquet partitionné Hive** (`partition_cols=["year", "sport_type"]`) et **partition pruning** (lecture des seuls fichiers utiles).
2. **DuckDB** : moteur SQL analytique (*OLAP*) embarqué, qui interroge les fichiers Parquet sans serveur ni chargement préalable.
3. **SQL moderne** :
   - `read_parquet(..., hive_partitioning = true)` ;
   - `generate_series` pour un calendrier continu en SQL ;
   - **`WITH RECURSIVE`** pour les moyennes mobiles exponentielles (EMA) jour après jour, en SQL pur ;
   - **`QUALIFY`** pour filtrer sur une window function sans sous-requête ;
   - **`PIVOT`** natif pour croiser année × sport.
4. **Modélisation de la charge (PMC)** :
   - **CTL (*chronic training load*, 42 jours)** : niveau de forme ;
   - **ATL (*acute training load*, 7 jours)** : fatigue récente ;
   - **TSB (*training stress balance* = CTL − ATL)** : fraîcheur le jour J ;
   - **ACWR (*acute:chronic workload ratio* = ATL / CTL)** : zone optimale (`0.8 – 1.3`) vs risque de surcharge (`> 1.5`).

## Résultats (mode démo)

- 414 lignes Bronze → 411 séances validées sur 2 ans.
- 6 partitions Parquet (2 années × 3 sports).
- Table Gold `pmc_daily` de 699 jours, exportée en Parquet.

---

## Modes d'exécution

- **Démo (`MODE = "demo"`, par défaut)** : génère 2 années périodisées (blocs foncier, affûtage, pic de forme, bloc trail estival), soit ~410 séances.
- **Données réelles (`MODE = "strava_csv"`)** : un `activities.csv` Strava ou celui produit par [`export_coros_to_csv.py`](../02_multisource_training_wellness_sql/export_coros_to_csv.py).
