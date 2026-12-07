# Projet 01 — Pipeline ETL Multi-Sports (Pandas, Parquet & SQL)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/timothegratuze/sports-data-engineering-colab/blob/main/01_endurance_etl_pandas_sql/01_endurance_etl_pandas_sql.ipynb)

Premier mini-projet idéal pour débuter en **Data Engineering** avec des données de **Running, Trail et Vélo** (compatibles avec un export Strava FR/EN incluant les séances synchronisées depuis une montre **COROS**).

---

## Objectifs pédagogiques

1. **Ingestion & Audit (Bronze)** : charger un CSV brut et repérer les pièges classiques (colonnes dupliquées `Distance` vs `Distance.1`, dates en français, virgules décimales, doublons, valeurs aberrantes).
2. **Nettoyage & Feature Engineering (Silver)** : transformer et normaliser les données avec **Pandas** (`pace_min_per_km`, `speed_kmh`, `km_effort`).
3. **Qualité de données (Data Quality)** : écrire des assertions automatiques pour garantir qu'aucune donnée corrompue ne passe en production.
4. **Stockage optimisé** : comparer concrètement **CSV vs Parquet** (taille sur disque et vitesse de lecture).
5. **Couche analytique SQL (Gold)** : charger la table propre dans **SQLite** et écrire 5 requêtes SQL progressives (`GROUP BY`, `CASE WHEN`, `HAVING` et *Window Functions* `SUM() OVER` / `ROW_NUMBER() OVER`).
6. **Restitution** : générer un mini-dashboard **Matplotlib** directement à partir des tables SQL.

---

## Deux modes d'exécution

- **Mode Démo (`MODE = "demo"`, par défaut)** : génère automatiquement un export Strava synthétique réaliste (180 séances sur 12 mois avec des pièges volontaires) pour que le notebook fonctionne en 1 clic pour toute la communauté.
- **Mode Personnel (`MODE = "strava_csv"`)** : utilise ton propre fichier `activities.csv` issu d'un export Strava (qui contient aussi tes activités COROS synchronisées). Sur Google Colab, le notebook propose d'importer le fichier localement dans ta session temporaire — rien n'est jamais envoyé sur Git.
