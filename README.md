# Sports Data Engineering — pipelines de données d'endurance

[![CI](https://github.com/timothegratuze/sports-data-engineering-colab/actions/workflows/ci.yml/badge.svg)](https://github.com/timothegratuze/sports-data-engineering-colab/actions/workflows/ci.yml)
[![Plateforme](https://github.com/timothegratuze/sports-data-engineering-colab/actions/workflows/platform.yml/badge.svg)](https://github.com/timothegratuze/sports-data-engineering-colab/actions/workflows/platform.yml)

Pipelines de données de bout en bout sur des données réelles de sport d'endurance (exports **Strava**, montres **COROS**, fichiers binaires **`.fit`**) : ingestion de sources sales, contrôles qualité, modélisation analytique, stockage colonnaire et analytique SQL avancée.

- **Projets 01 à 04** : quatre notebooks, chacun **exécutable en un clic sur Google Colab** grâce à un générateur de données synthétiques réalistes (pièges inclus).
- **Projet 05** : la version industrialisée, une **plateforme orchestrée par Dagster** (ingestion COROS / Strava → DuckDB → modèles et tests **dbt** → dashboard **Evidence**), dockerisée, testée en CI et **déployée** : [dashboard en ligne](https://timothegratuze.github.io/sports-data-engineering-colab/).

![Performance Management Chart calculé en SQL DuckDB](docs/img/p04_pmc_dashboard.png)
<sub>Projet 04 — Performance Management Chart (CTL / ATL / TSB) calculé en SQL pur (`WITH RECURSIVE`) avec DuckDB, directement sur un data lake Parquet partitionné Hive.</sub>

---

## Stack

`Python` · `Pandas` · `SQL` (SQLite, DuckDB) · `dbt` · `Dagster` · `Parquet` / `PyArrow` · `Docker` · `Evidence` · `fitdecode` · `Matplotlib` · `pytest` · `sqlfluff` · `GitHub Actions` / `GitHub Pages` · `Google Colab`

## Compétences démontrées

- **Ingestion de sources hétérogènes et sales** : CSV Strava FR/EN (dates en français, virgules décimales, colonnes dupliquées), cache SQLite COROS, fichiers binaires `.fit` / `.fit.gz`.
- **Architecture médaillon** (Bronze → Silver → Gold) appliquée de façon homogène aux quatre pipelines.
- **Data quality** : audit Bronze (doublons, types, valeurs manquantes, pics capteurs) et assertions bloquantes avant chaque publication en Gold.
- **Modélisation analytique** : modèle en étoile (`dim_date`, `fact_activities`, `fact_wellness`), gestion du grain et du piège du *fan-out*.
- **Stockage** : Parquet, data lake partitionné Hive (`year=` / `sport_type=`) et *partition pruning*.
- **SQL avancé** : window functions (`LAG`, `ROW_NUMBER`, fenêtres glissantes `ROWS BETWEEN`), CTE, `WITH RECURSIVE`, `QUALIFY`, `PIVOT`, `generate_series`.
- **Séries temporelles haute fréquence** : rééchantillonnage 1 Hz, interpolation bornée, détection des pauses, lissage.
- **Privacy by design** : masquage GPS des zones domicile, aucune donnée personnelle dans le dépôt.
- **Orchestration et transformation** : assets Dagster (ingestion, modèles dbt, export), contrôles bloquants, planification et sensor ; dbt en couches staging / intermediate / marts, tests de données et tests unitaires.
- **Industrialisation** : image Docker, docker-compose (webserver + daemon Dagster), CI GitHub Actions (lint SQL, tests, pipeline complet, build Docker) et déploiement continu du dashboard sur GitHub Pages.
- **Qualité logicielle** : helpers partagés factorisés dans un package Python testé (`pytest`), et CI qui exécute les 4 notebooks de bout en bout à chaque push.

## Organisation du dépôt

```text
.
├── 01_… à 04_…/          Un notebook + README par pipeline
├── 05_endurance_data_platform/   Plateforme Dagster + dbt + DuckDB + Evidence (Docker, CI, Pages)
├── src/sportsde/         Package des helpers partagés par les notebooks
│   ├── strava.py         Normalisation des exports Strava FR/EN (dates, décimales, sports)
│   ├── coros.py          Lecture du cache SQLite coros-mcp (activités, sommeil, HRV)
│   ├── demo.py           Générateurs de données démo synthétiques
│   ├── colab.py          Chargement des fichiers personnels (local ou import Colab)
│   └── storage.py        Benchmark de lecture des formats de stockage
├── tests/                Tests unitaires pytest du package
├── .github/workflows/    ci.yml : package + notebooks (nbmake) · platform.yml : projet 05 + déploiement Pages
└── docs/img/             Captures des dashboards
```

Sur Google Colab, chaque notebook installe le package depuis GitHub s'il est absent : l'exécution reste en un clic.

---

## Architecture commune

```text
Source (générateur synthétique, export Strava / COROS, fichier .fit)
   │
   ▼
[Bronze]  Données brutes + audit (doublons, types, valeurs manquantes, aberrations)
   │
   ▼
[Silver]  Nettoyage + feature engineering + assertions qualité
   │
   ▼
[Stockage] Parquet (puis data lake partitionné Hive)
   │
   ▼
[Gold]    Modèle SQL (SQLite / DuckDB) + KPIs + dashboard
```

---

## Projets

| # | Projet | Sujet | Notebook |
|---|---|---|---|
| 01 | [ETL multi-sports](./01_endurance_etl_pandas_sql) | Pandas, assertions qualité, CSV vs Parquet, SQL analytique | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/timothegratuze/sports-data-engineering-colab/blob/main/01_endurance_etl_pandas_sql/01_endurance_etl_pandas_sql.ipynb) |
| 02 | [Modèle en étoile multi-sources](./02_multisource_training_wellness_sql) | Entraînement × sommeil / HRV, grain, fan-out, `LAG()` | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/timothegratuze/sports-data-engineering-colab/blob/main/02_multisource_training_wellness_sql/02_multisource_training_wellness_sql.ipynb) |
| 03 | [Télémétrie binaire `.fit`](./03_coros_fit_telemetry) | Décodage binaire, séries 1 Hz, privacy zone GPS, dérive cardiaque | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/timothegratuze/sports-data-engineering-colab/blob/main/03_coros_fit_telemetry/03_coros_fit_telemetry.ipynb) |
| 04 | [Charge d'entraînement DuckDB](./04_training_load_duckdb) | Data lake Parquet Hive, DuckDB, PMC en `WITH RECURSIVE` | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/timothegratuze/sports-data-engineering-colab/blob/main/04_training_load_duckdb/04_training_load_duckdb.ipynb) |
| 05 | [Plateforme de données](./05_endurance_data_platform) | Dagster, dbt, DuckDB, Docker, Evidence, CI/CD | [Dashboard en ligne](https://timothegratuze.github.io/sports-data-engineering-colab/) |

Les notebooks sont committés **avec leurs sorties** (exécution en mode démo) : tableaux et graphiques sont lisibles directement sur GitHub.

### 01 — ETL multi-sports (Pandas, Parquet, SQL)

- **Problème** : un export Strava brut est inexploitable tel quel (colonnes `Distance` / `Distance.1`, dates en français, doublons, fréquence cardiaque manquante).
- **Choix** : nettoyage et normalisation Pandas, features métier (`pace_min_per_km`, `km_effort`), assertions qualité bloquantes, chargement SQLite et requêtes analytiques (`CASE WHEN`, `HAVING`, `SUM() OVER`, `ROW_NUMBER() OVER`).
- **Résultat (démo)** : 186 lignes Bronze → 182 lignes Silver (3 doublons d'ID, 7 % de FC manquante détectés), 100 % des contrôles qualité passés.

![Dashboard projet 01](docs/img/p01_dashboard.png)

### 02 — Modèle en étoile multi-sources (entraînement × sommeil / HRV)

- **Problème** : croiser des séances (N par jour) et des nuits (0 ou 1 par jour) sans gonfler les métriques par une jointure naïve.
- **Choix** : dimension calendrier continue `dim_date`, deux tables de faits au grain explicite, contrôles d'intégrité référentielle, vue Gold `v_daily_athlete_mart` (`LEFT JOIN` + `COALESCE`), `LAG()` pour l'effet de la charge J-1 sur la HRV de J, alertes fatigue par CTE.
- **Résultat (démo)** : 180 jours continus, 149 séances (dont 14 jours multi-séances), 10 nuits manquantes gérées, 43 jours d'alerte fatigue détectés. La HRV moyenne passe d'environ 68 ms après un jour de repos à environ 56 ms après une grosse charge.
- **Ingestion réelle** : script [`export_coros_to_csv.py`](./02_multisource_training_wellness_sql/export_coros_to_csv.py) qui convertit le cache SQLite COROS en CSV.

![Dashboard projet 02](docs/img/p02_dashboard.png)

### 03 — Télémétrie binaire `.fit` (séries temporelles 1 Hz)

- **Problème** : exploiter les données brutes seconde par seconde d'une montre (pauses, micro-coupures capteurs, pics aberrants, coordonnées GPS sensibles).
- **Choix** : décodage `fitdecode` (*semicircles* → degrés), distinction pauses réelles / micro-coupures, rééchantillonnage 1 Hz avec interpolation bornée, lissage 15 s, masquage des 300 premiers et derniers mètres GPS, splits au kilomètre, zones FC et *aerobic decoupling* (`Pa:Hr`) en SQL.
- **Résultat (démo)** : 3 900 points, 12,17 km, D+ lissé de 231 m, 192 points GPS masqués, dérive cardiaque de 3,2 %, Parquet 52 % plus léger que le CSV.

![Dashboard projet 03](docs/img/p03_dashboard.png)

### 04 — Charge d'entraînement, data lake Parquet et DuckDB

- **Problème** : suivre forme, fatigue et risque de surcharge sur deux saisons à partir de la charge de chaque séance.
- **Choix** : charge par séance (TRIMP), data lake Parquet partitionné Hive (`year=` / `sport_type=`), requêtes DuckDB directement sur les fichiers (`read_parquet`), calendrier via `generate_series`, moyennes mobiles exponentielles CTL / ATL en `WITH RECURSIVE`, `QUALIFY`, `PIVOT`, ratio ACWR.
- **Résultat (démo)** : 411 séances sur 2 ans, 6 partitions Parquet, table Gold `pmc_daily` de 699 jours (voir le graphique en tête de page).

### 05 — Plateforme de données (Dagster, dbt, DuckDB, Evidence)

- **Problème** : passer du notebook à un pipeline de production qui ingère les vraies sources (cache COROS, export Strava), se rejoue sans effet de bord, se teste et se déploie.
- **Choix** : ingestion Python idempotente avec isolation démo/réel et remplacement complet par source active (archive Parquet conservée par instantané) ; transformations dbt (seed de référence, `fct_activities`, PMC récursif, mart quotidien sans *fan-out*) ; tests dbt remontés en asset checks Dagster bloquants ; job, planification quotidienne et sensor de dépôt d'export ; image Docker ; CI qui lint le SQL et le Python, teste, exécute le pipeline, construit l'image et publie le dashboard Evidence et la documentation dbt sur GitHub Pages.
- **Résultat (démo)** : 73 nœuds dbt au vert (modèles, seed, 60 tests de données, 3 tests unitaires), 58 asset checks évalués par run, PMC identique au notebook 04 sur les mêmes données. Le test unitaire TRIMP a révélé un piège DuckDB (`greatest(NULL, x)` renvoie `x`), corrigé.

---

## Confidentialité (privacy by design)

Ce dépôt ne contient **aucune donnée personnelle**. Le `.gitignore` bloque les exports (`.zip`, `.csv`, `.fit`, `.gpx`, `.parquet`, `.db`, `.duckdb`) et le dossier `data/`. Le dashboard public du projet 05 n'affiche que des données démo, ce que la CI vérifie avant chaque déploiement. Les notebooks tournent sur des données synthétiques, ou sur des exports personnels chargés localement dans la session Colab, sans jamais passer par Git.

> **Données COROS réelles** : la procédure d'extraction (activités + sommeil / HRV) est décrite dans le [projet 02](./02_multisource_training_wellness_sql/README.md#ingestion-des-donn%C3%A9es-coros-r%C3%A9elles-activit%C3%A9s--sommeil--hrv).

---

## Exécution

- **Sans installation** : badge *Open in Colab* de chaque projet ci-dessus.
- **En local** :
  ```bash
  git clone https://github.com/timothegratuze/sports-data-engineering-colab.git
  cd sports-data-engineering-colab
  pip install -e ".[test]" jupyter
  jupyter notebook
  ```
- **Tests** :
  ```bash
  pytest                                    # tests unitaires du package
  pytest --nbmake 0*/*.ipynb                # exécution des 4 notebooks en mode démo
  ```
