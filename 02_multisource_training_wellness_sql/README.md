# Projet 02 — Modèle en étoile multi-sources (entraînement × sommeil / HRV)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/timothegratuze/sports-data-engineering-colab/blob/main/02_multisource_training_wellness_sql/02_multisource_training_wellness_sql.ipynb)

Intégration de **deux sources hétérogènes** au grain différent (séances d'entraînement et métriques nocturnes sommeil / HRV / FC de repos) dans un **modèle en étoile**, sans les erreurs de jointure classiques.

![Dashboard projet 02](../docs/img/p02_dashboard.png)

---

## Modèle en étoile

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

## Points techniques

1. **Grain et piège du *fan-out*** : une jointure naïve `fact_activities JOIN fact_wellness` compte deux fois la même nuit les jours à deux séances. Le notebook démontre l'erreur puis la corrige.
2. **Dimension calendrier `dim_date`** : colonne vertébrale temporelle continue qui conserve les jours de repos et rend les moyennes glissantes justes.
3. **Intégrité référentielle multi-tables** : assertions sur clés primaires, clés étrangères et bornes physiologiques.
4. **SQL (`SQLite`)** :
   - vue Gold `v_daily_athlete_mart` (`LEFT JOIN` + `COALESCE`) ;
   - `CASE WHEN` pour croiser sommeil et fréquence cardiaque à l'effort ;
   - `LAG()` pour mesurer l'effet de la charge (TRIMP normalisé / `Training Load` COROS, en J-1 et en cumul glissant 7j), de l'heure et du type d'entraînement de la veille (y compris séances sans distance comme la musculation et journées `Multi-sports`) sur le sommeil et la HRV du lendemain (J), avec contrôle semaine vs week-end ;
   - fenêtres glissantes 7 jours (`ROWS BETWEEN 6 PRECEDING AND CURRENT ROW`) ;
   - alertes fatigue par CTE ;
   - matrice de corrélations de Spearman (`J-1 → J`) globale (heatmap) et déclinée par sport.

## Résultats (mode démo)

- 180 jours continus, 149 séances (dont 14 jours multi-séances), 10 nuits manquantes gérées.
- 43 jours d'alerte fatigue détectés.
- HRV moyenne d'environ 68 ms après un jour de repos contre environ 56 ms après une grosse charge.

---

## Modes d'exécution

- **Démo (`MODE = "demo"`, par défaut)** : génère deux exports synthétiques sur 180 jours (jours multi-séances, nuits manquantes, corrélations physiologiques réalistes).
- **Données réelles (`MODE = "custom_csv"`)** : un export Strava `activities.csv` et un export bien-être (Runalyze, Intervals.icu ou export COROS, voir ci-dessous).

---

## Ingestion des données COROS réelles (activités + sommeil / HRV)

COROS ne propose pas d'export CSV en libre-service pour le sommeil, la VFC (HRV) et la FC de repos. L'extraction de l'historique complet s'appuie sur l'outil open source communautaire [`cygnusb/coros-mcp`](https://github.com/cygnusb/coros-mcp), dont le cache SQLite est converti en CSV par le script [`export_coros_to_csv.py`](./export_coros_to_csv.py) de ce projet.

> **Sécurité et vie privée**
> - L'outil utilise l'**API non officielle** du COROS Training Hub.
> - Les jetons d'authentification sont stockés localement dans le coffre-fort du système (*keyring* Windows / macOS).
> - Ne jamais committer les exports CSV, la base `cache.db` ni aucun identifiant ou fichier `.env`, que ce soit sur Git ou dans un notebook Colab public.

### 1. Installer `coros-mcp` (hors de ce dépôt)

Dans un dossier séparé (par exemple `tools/` à côté du dépôt) :

**Windows (PowerShell) :**
```powershell
mkdir tools
cd tools
git clone https://github.com/cygnusb/coros-mcp.git
cd coros-mcp
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
```

**macOS / Linux :**
```bash
mkdir -p tools && cd tools
git clone https://github.com/cygnusb/coros-mcp.git
cd coros-mcp
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

### 2. S'authentifier sur le compte COROS

```bash
coros-mcp auth
```
La commande demande l'**email**, le **mot de passe** COROS et la **région** (`eu`, `us` ou `asia`).

> `coros-mcp auth` récupère le token Web (activités, HRV, FC de repos, charge) et le token Mobile (phases de sommeil). La connexion mobile peut déconnecter l'application COROS du téléphone ; il suffit de s'y reconnecter. Pour l'éviter, `coros-mcp auth-web` ne récupère que le token Web (le token mobile est alors demandé au premier appel sommeil).

### 3. Synchroniser l'historique dans le cache SQLite local

```bash
# 2 dernières années par défaut, ou date de début explicite (YYYYMMDD)
coros-mcp sync --from 20240101

# Vérifier les données stockées dans ~/.config/coros-mcp/cache.db
coros-mcp cache-status
```

### 4. Convertir le cache SQLite en CSV

Depuis la racine du dépôt (le script s'appuie sur le package `sportsde` du dépôt et ouvre le cache en lecture seule), il écrit dans `../data/coros`, hors du dépôt Git :

```bash
pip install -e .
python 02_multisource_training_wellness_sql/export_coros_to_csv.py --out ../data/coros
```

Fichiers produits :
- `activities.csv` (séances, distance, dénivelé, durée, FC moyenne, `Training Load` optionnel) ;
- `wellness.csv` (heures de sommeil, sommeil profond, HRV nocturne, FC de repos, score sommeil, et phases détaillées `rem_sleep_min` / `light_sleep_min` / `awake_min` / `sleep_avg_hr` optionnelles).

### 5. Exécuter le notebook sur ces données

1. Ouvrir le notebook via le badge **Open in Colab** en haut de cette page.
2. Dans la cellule de configuration, passer `MODE = "custom_csv"`.
3. Exécuter le notebook : Colab propose d'importer `activities.csv` et `wellness.csv` dans la session temporaire (les données disparaissent à la fermeture de la session).
