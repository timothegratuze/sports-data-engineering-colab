# Projet 04 — Charge d'Entraînement (PMC : CTL / ATL / TSB), Data Lake Parquet & DuckDB

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/timothegratuze/sports-data-engineering-colab/blob/main/04_training_load_duckdb/04_training_load_duckdb.ipynb)

Quatrième mini-projet du parcours Data Engineering : découvrir la **Modern Data Stack** avec **DuckDB** et un **Data Lake Parquet partitionné Hive**, appliqués au suivi physiologique de la charge d'entraînement (**Performance Management Chart — PMC**).

---

## Architecture Modern Data Stack

```text
Source (Démo 2 ans ou Export Strava / COROS)
   │
   ▼
[1. Bronze]  Audit brut des séances
   │
   ▼
[2. Silver]  Calcul du session_load (TRIMP) + Écriture Data Lake Parquet
             partitionné Hive : silver_lake/year=YYYY/sport_type=.../*.parquet
   │
   ▼
[3. Gold]    Requêtes SQL analytiques DIRECTEMENT sur Parquet avec DuckDB
             (read_parquet, generate_series, WITH RECURSIVE, QUALIFY, PIVOT)
   │
   ▼
[4. Restitution] Dashboard PMC : Fitness (CTL), Fatigue (ATL), Forme (TSB) & ACWR
```

---

## Notions Data Engineering & Sport abordées

1. **Data Lake Parquet Partitionné Hive** (`partition_cols=["year", "sport_type"]`) et **Partition Pruning** (ne lire que les fichiers utiles).
2. **DuckDB** : moteur SQL analytique (*OLAP*) embarqué, capable de requêter des fichiers Parquet directement sans charger les données dans un serveur tiers.
3. **SQL Moderne** :
   - `read_parquet(..., hive_partitioning = true)`
   - `generate_series` pour générer un calendrier continu en SQL
   - **`WITH RECURSIVE`** pour calculer des moyennes mobiles exponentielles (EMA) jour après jour en SQL pur
   - **`QUALIFY`** pour filtrer sur une *Window Function* sans sous-requête
   - **`PIVOT`** natif pour croiser Année × Sport
4. **Modélisation de charge (PMC)** :
   - **CTL (*Chronic Training Load* — 42 jours)** : niveau de forme / condition physique.
   - **ATL (*Acute Training Load* — 7 jours)** : fatigue récente.
   - **TSB (*Training Stress Balance* = CTL − ATL)** : fraîcheur / état de forme le jour J.
   - **ACWR (*Acute:Chronic Workload Ratio* = ATL / CTL)** : zone optimale (`0.8 – 1.3`) vs risque de surcharge (`> 1.5`).

---

## Deux modes d'exécution

- **Mode Démo (`MODE = "demo"`, par défaut)** : génère 2 années complètes périodisées (blocs fonciers, affûtage, pic de forme, bloc trail estival) avec ~350 séances.
- **Mode Personnel (`MODE = "strava_csv"`)** : compatible avec ton `activities.csv` Strava ou celui généré par [`export_coros_to_csv.py`](../02_multisource_training_wellness_sql/export_coros_to_csv.py).
