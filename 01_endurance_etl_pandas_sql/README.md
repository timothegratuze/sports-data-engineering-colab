# Projet 01 — Pipeline ETL multi-sports (Pandas, Parquet & SQL)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/timothegratuze/sports-data-engineering-colab/blob/main/01_endurance_etl_pandas_sql/01_endurance_etl_pandas_sql.ipynb)

Pipeline ETL complet sur un export d'activités **Running, Trail et Vélo** (export Strava FR/EN, séances synchronisées depuis une montre **COROS** incluses) : de l'export brut et sale à un mini data warehouse SQL interrogeable.

![Dashboard projet 01](../docs/img/p01_dashboard.png)

---

## Pipeline

1. **Ingestion et audit (Bronze)** : chargement du CSV brut et détection des défauts (colonnes dupliquées `Distance` / `Distance.1`, dates en français, virgules décimales, doublons, valeurs aberrantes).
2. **Nettoyage et feature engineering (Silver)** : normalisation Pandas et features métier (`pace_min_per_km`, `speed_kmh`, `km_effort`).
3. **Data quality** : assertions bloquantes ; le pipeline s'arrête plutôt que de publier une donnée corrompue.
4. **Stockage** : comparaison **CSV vs Parquet** (taille sur disque, temps de lecture, conservation des types).
5. **Couche analytique (Gold)** : chargement dans **SQLite** et 5 requêtes (`GROUP BY`, `CASE WHEN`, `HAVING`, window functions `SUM() OVER` / `ROW_NUMBER() OVER`).
6. **Restitution** : dashboard **Matplotlib** alimenté directement par les tables SQL.

## Résultats (mode démo)

- 186 lignes Bronze → 182 lignes Silver : 3 doublons d'ID et 7 % de FC manquante détectés.
- 100 % des contrôles qualité passés avant chargement en Gold.

---

## Modes d'exécution

- **Démo (`MODE = "demo"`, par défaut)** : génère un export Strava synthétique réaliste (180 séances sur 12 mois, défauts de qualité volontaires). Exécutable en un clic.
- **Données réelles (`MODE = "strava_csv"`)** : utilise un fichier `activities.csv` issu d'un export Strava. Sur Google Colab, le fichier est importé dans la session temporaire ; rien n'est envoyé sur Git.
