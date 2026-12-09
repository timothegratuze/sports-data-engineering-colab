# Projet 05 — Plateforme de données d'endurance (Dagster, dbt, DuckDB, Evidence)

[![Plateforme](https://github.com/timothegratuze/sports-data-engineering-colab/actions/workflows/platform.yml/badge.svg)](https://github.com/timothegratuze/sports-data-engineering-colab/actions/workflows/platform.yml)

**Dashboard en ligne (données démo) : https://timothegratuze.github.io/sports-data-engineering-colab/** · [documentation dbt et lineage](https://timothegratuze.github.io/sports-data-engineering-colab/dbt/index.html)

Les projets 01 à 04 sont des notebooks. Celui-ci est la version industrialisée du même sujet : un pipeline de bout en bout, orchestré, testé, conteneurisé et déployé, qui ingère un export **COROS** ou **Strava** et publie un dashboard de suivi de la charge d'entraînement et de la récupération.

---

## Architecture

```text
Sources (SOURCE_MODE)
  demo        générateur synthétique (sportsde.demo)
  coros       cache SQLite de coros-mcp, lu en lecture seule (sportsde.coros)
  strava_csv  activities.csv (+ wellness.csv) déposés dans data/inbox
        │
        ▼  Dagster · asset raw_sources (Python)
           contrat de colonnes, archive Parquet datée (data/landing), remplacement complet par source active
[DuckDB warehouse_demo.duckdb (démo) ou warehouse.duckdb (réel) · schéma raw]
        │
        ▼  Dagster · assets dbt (dagster-dbt), un asset par modèle
           staging      stg_activities, stg_wellness          typage, dédoublonnage, bornes, mapping sport (seed)
           intermediate int_session_load                      charge TRIMP par séance
           marts        dim_date, fct_activities, fct_wellness_daily,
                        fct_daily_training_load (PMC récursif), mart_athlete_daily, mart_weekly_summary
           tests dbt (données + unitaires) → asset checks Dagster, bloquants
        │
        ▼  Dagster · asset marts_export
           un Parquet par mart + endurance.duckdb (format 1.x) pour le dashboard
[Evidence] site statique → GitHub Pages (CI, données démo) avec la documentation dbt sous /dbt/
```

Automatisation Dagster : job `endurance_pipeline`, planification quotidienne à 6 h (Europe/Paris) et sensor sur `data/inbox/` qui lance un run dès qu'un nouvel export y est déposé. Les deux sont désactivés par défaut et s'activent depuis l'UI.

## Choix techniques

- **DuckDB plutôt qu'un Postgres** : volumétrie d'un athlète (quelques milliers de lignes par an), moteur analytique embarqué, aucun serveur à opérer. Le même SQL tourne en local, en CI et dans Docker.
- **Ingestion idempotente et isolation démo / réel** : un export Strava ou un cache COROS contient tout l'historique. Le mode `demo` écrit dans un warehouse dédié (`warehouse_demo.duckdb`) pour ne jamais polluer les données réelles (`warehouse.duckdb`). À chaque run, les tables `raw` sont remplacées intégralement par la source active (`SOURCE_MODE`) dans une transaction — garantissant une source active unique à la fois — tandis que l'instantané est archivé par source en Parquet (`landing/<entité>/source=…/ingested_at=…/`) pour audit ou rejeu.
- **Python pour l'extraction, dbt pour la logique métier** : Python ne fait que projeter les exports sur un contrat de colonnes (dates françaises, virgules décimales, schéma COROS). Dédoublonnage, bornes physiologiques, mapping des sports et calculs sont en SQL versionné, documenté et testé.
- **`fct_activities` matérialisée en table complète** : tant que les sources livrent des instantanés complets de quelques milliers de lignes, la reconstruction complète prend quelques millisecondes et garantit sans complexité cachée la prise en compte des séances supprimées comme des changements de paramètres physiologiques (`hr_rest`, `hr_max`). Un modèle incrémental n'aura de sens qu'avec une source delta (API Strava).
- **PMC en SQL récursif** : CTL et ATL sont des moyennes exponentielles calculées jour après jour (`WITH RECURSIVE`). Le résultat est identique, à 0,0 près, à celui du notebook 04 sur les mêmes données.
- **Tests à plusieurs niveaux** :
  - contrat des tables `raw` vérifié par des asset checks Python bloquants ;
  - 60 tests de données dbt : unicité, non-nullité, valeurs acceptées, intégrité référentielle, bornes, source active unique, absence de *fan-out*, cohérence TSB = CTL − ATL de la veille ;
  - 3 tests unitaires dbt (logique TRIMP, nettoyage et dédoublonnage par source, FC du jour pondérée par la durée) ;
  - pytest sur l'ingestion, les Definitions Dagster, le sensor, et un test d'intégration qui exécute le job complet.

  Le test unitaire TRIMP a révélé un piège DuckDB : `greatest(NULL, 0.10)` renvoie `0.10`. Sans correction, une séance sans fréquence cardiaque aurait reçu un faux TRIMP au lieu du repli prévu.
- **Builds reproductibles** : toutes les dépendances Python, transitives comprises, sont figées par `uv pip compile` dans `requirements.lock` (image Docker) et `requirements-dev.lock` (CI, développement). Les commandes de régénération sont en tête des fichiers `requirements*.in`.
- **Dashboard découplé du warehouse** : DuckDB n'accepte qu'un processus écrivain. Le dashboard lit un export dédié, et les runs Dagster sont sérialisés (`max_concurrent_runs: 1`).
- **Vie privée** : `data/` n'est jamais versionné. La CI et le site public tournent uniquement en mode démo, et un garde-fou de la CI vérifie que les marts publiés ne contiennent que des données démo. Le cache COROS est monté en lecture seule et ouvert en `mode=ro`.

## Exécution

### Avec Docker

```bash
cd 05_endurance_data_platform
docker compose up --build                       # UI Dagster : http://localhost:3000
docker compose --profile dashboard up --build   # + dashboard Evidence : http://localhost:3001
```

Dans l'UI Dagster : *Jobs → endurance_pipeline → Materialize all*. Le dashboard se lance une fois que les marts ont été produits.

Copier `.env.example` en `.env` pour changer de source :
- `SOURCE_MODE=coros` et `COROS_CACHE_DIR` = dossier contenant `cache.db` de [coros-mcp](../02_multisource_training_wellness_sql/README.md#ingestion-des-donn%C3%A9es-coros-r%C3%A9elles-activit%C3%A9s--sommeil--hrv) ;
- `SOURCE_MODE=strava_csv`, puis déposer `activities.csv` (et éventuellement `wellness.csv`) dans `data/inbox/`, et activer le sensor `inbox_sensor`.

### En local (sans Docker)

```bash
cd 05_endurance_data_platform
python -m venv .venv && source .venv/bin/activate     # Windows : .venv\Scripts\activate
pip install -r requirements-dev.lock                  # versions figées, identiques à la CI
pip install --no-deps -e .. -e .

dagster dev -m endurance_pipeline.definitions        # UI : http://localhost:3000

# ou en ligne de commande
dagster job execute -m endurance_pipeline.definitions -j endurance_pipeline
pytest                                              # tests (dont le job complet)
sqlfluff lint dbt/models dbt/tests                  # lint SQL
ruff check endurance_pipeline tests                 # lint Python

cd dbt && dbt build --profiles-dir .                 # dbt seul, après une ingestion

cd ../dashboard && npm ci && npm run sources && npm run dev   # dashboard local
```

## Arborescence

```text
05_endurance_data_platform/
├── endurance_pipeline/      Code Dagster : config, ingestion, assets, ressources, job/schedule/sensor
├── dbt/                     Projet dbt (seed, staging, intermediate, marts, tests, macros)
├── dashboard/               Projet Evidence (sources SQL, pages)
├── tests/                   pytest (ingestion, Definitions, sensor, intégration)
├── docker/                  Configuration Dagster des conteneurs (instance, workspace)
├── Dockerfile, docker-compose.yml, .env.example, requirements*.lock
└── dagster_home/            Instance Dagster locale (dagster dev)
```

## Limites connues

- Une seule source active à la fois dans le warehouse (un chargement remplace le précédent). Combiner COROS et Strava simultanément demanderait un rapprochement inter-sources (date, sport, durée) avec règle de priorité.
- Pas d'ingestion de la télémétrie `.fit` seconde par seconde (projet 03) ni de l'API Strava (OAuth).
