# Projet 02 — Modèle en Étoile Multi-Sources & Jointures SQL (Entraînement × Sommeil/HRV)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/timothegratuze/sports-data-engineering-colab/blob/main/02_multisource_training_wellness_sql/02_multisource_training_wellness_sql.ipynb)

Deuxième mini-projet du parcours Data Engineering : apprendre à **croiser deux sources hétérogènes** (séances d'entraînement + métriques nocturnes Sommeil / HRV / FC de repos) avec un **modèle en étoile** sans tomber dans les pièges classiques de jointure.

---

## Architecture du Modèle en Étoile

```text
               ┌──────────────────────┐
               │       dim_date       │
               │ (calendrier continu) │
               └──────────┬───────────┘
                          │
           ┌──────────────┴──────────────┐
           ▼                             ▼
┌─────────────────────┐       ┌─────────────────────┐
│   fact_activities   │       │    fact_wellness    │
│ (N séances / jour)  │       │ (0 ou 1 nuit / jour)│
└─────────────────────┘       └─────────────────────┘
```

---

## Notions Data Engineering abordées

1. **Gestion de granularité (*Grain Mismatch* & piège du *Fan-out*)** : pourquoi une jointure naïve `fact_activities JOIN fact_wellness` gonfle artificiellement les heures de sommeil les jours à 2 séances — et comment l'éviter.
2. **Table de dimension calendrier (`dim_date`)** : créer une colonne vertébrale temporelle continue pour ne jamais perdre les jours de repos ni casser les moyennes glissantes.
3. **Intégrité référentielle multi-tables** : assertions de clés primaires, clés étrangères et bornes physiologiques.
4. **Jointures & Window Functions avancées en SQL (`SQLite`)** :
   - Vue Gold `v_daily_athlete_mart` (`LEFT JOIN` + `COALESCE`).
   - `CASE WHEN` pour croiser sommeil et fréquence cardiaque à l'effort.
   - `LAG()` pour mesurer l'impact de la charge de la veille (J-1) sur la HRV du lendemain (J).
   - Fenêtres glissantes 7 jours (`ROWS BETWEEN 6 PRECEDING AND CURRENT ROW`).
   - Système d'alertes fatigue par CTE.

---

## Deux modes d'exécution

- **Mode Démo (`MODE = "demo"`, par défaut)** : génère deux exports synthétiques réalistes sur 180 jours (avec jours multi-séances, nuits manquantes et corrélations physiologiques réalistes).
- **Mode Personnel (`MODE = "custom_csv"`)** : compatible avec un export Strava `activities.csv` et un export bien-être (Runalyze, Intervals.icu ou export COROS).
