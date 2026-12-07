# Sports Data Engineering Labs (Google Colab)

Une collection de mini-projets pratiques et progressifs pour apprendre les fondamentaux du **Data Engineering** (Pandas, SQL, Parquet, Qualité de données, Architecture Médaillon) à travers les **sports d'endurance** (Running, Trail, Vélo — exports Strava & montres COROS).

Conçu pour être **100 % exécutable en 1 clic sur Google Colab**, même sans données personnelles grâce à un mode démo intégré.

---

## Architecture type des projets

```text
Source (Mode Démo ou Export Strava / COROS)
   │
   ▼
[1. Bronze]  Données brutes + Audit (doublons, types, valeurs manquantes)
   │
   ▼
[2. Silver]  Nettoyage Pandas + Feature Engineering + Tests Qualité
   │
   ▼
[3. Parquet] Stockage colonnaire optimisé (comparaison CSV vs Parquet)
   │
   ▼
[4. Gold]    Mini Data Warehouse SQL + KPIs + Dashboard Matplotlib
```

---

## Liste des projets

| # | Projet | Statut | Notions Data Engineering | Google Colab |
|---|---|---|---|---|
| 01 | [01_endurance_etl_pandas_sql](./01_endurance_etl_pandas_sql) | **Disponible** | Architecture Médaillon, Pandas, Assertions Qualité, Parquet, SQL (`GROUP BY`, `CASE WHEN`, `HAVING`, *Window Functions*) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/timothegratuze/sports-data-engineering-colab/blob/main/01_endurance_etl_pandas_sql/01_endurance_etl_pandas_sql.ipynb) |
| 02 | [02_multisource_training_wellness_sql](./02_multisource_training_wellness_sql) | **Disponible** | Modèle en étoile (`dim_date`, `fact_*`), piège du *Fan-out*, `LEFT JOIN`, `COALESCE`, `LAG()`, fenêtres glissantes 7j | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/timothegratuze/sports-data-engineering-colab/blob/main/02_multisource_training_wellness_sql/02_multisource_training_wellness_sql.ipynb) |
| 03 | [03_coros_fit_telemetry](./03_coros_fit_telemetry) | **Disponible** | Parsing binaire `.fit`/`.fit.gz` (`fitdecode`), Privacy Zone GPS, resampling 1 Hz, splits SQL, dérive cardiaque (`Pa:Hr`) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/timothegratuze/sports-data-engineering-colab/blob/main/03_coros_fit_telemetry/03_coros_fit_telemetry.ipynb) |
| 04 | [04_training_load_duckdb](./04_training_load_duckdb) | **Disponible** | Data Lake Parquet Hive, DuckDB (`read_parquet`, `WITH RECURSIVE` CTL/ATL/TSB, `QUALIFY`, `PIVOT`), ratio ACWR | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/timothegratuze/sports-data-engineering-colab/blob/main/04_training_load_duckdb/04_training_load_duckdb.ipynb) |

---

## Confidentialité (Privacy by Design)

Ce dépôt ne contient **aucune donnée personnelle**.  
Le fichier `.gitignore` bloque automatiquement les exports `.zip`, `.csv`, `.fit`, `.gpx`, `.parquet` et `.db`. Chacun peut tester les notebooks avec le générateur synthétique intégré, ou charger son propre export localement dans Colab sans jamais l'envoyer sur Git.

> **Tu as une montre COROS ?** Consulte le [tutoriel d'extraction COROS (Activités + Sommeil / HRV)](./02_multisource_training_wellness_sql/README.md#tutoriel--r%C3%A9cup%C3%A9rer-toutes-ses-donn%C3%A9es-coros-activit%C3%A9s--sommeil--hrv) pour récupérer automatiquement tes données en local et les analyser dans le Projet 02.

---

## Comment exécuter ou contribuer

- Clique directement sur un badge **Open in Colab** dans le tableau ci-dessus pour lancer un projet sans rien installer.
- Pour contribuer ou tester en local :
  ```bash
  git clone https://github.com/timothegratuze/sports-data-engineering-colab.git
  cd sports-data-engineering-colab
  ```
