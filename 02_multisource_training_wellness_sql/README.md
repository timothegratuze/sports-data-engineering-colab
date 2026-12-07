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
- **Mode Personnel (`MODE = "custom_csv"`)** : compatible avec un export Strava `activities.csv` et un export bien-être (Runalyze, Intervals.icu ou export COROS via le tutoriel ci-dessous).

---

## Tutoriel : Récupérer toutes ses données COROS (Activités + Sommeil / HRV)

COROS ne propose pas encore d'export CSV libre-service pour le sommeil, la VFC (HRV) et la FC de repos. Pour extraire l'ensemble de ton historique automatiquement en local, on peut s'appuyer sur l'outil open source communautaire [`cygnusb/coros-mcp`](https://github.com/cygnusb/coros-mcp) puis convertir son cache SQLite avec le script [`export_coros_to_csv.py`](./export_coros_to_csv.py) fourni dans ce projet.

> **Sécurité & vie privée**
> - Cet outil utilise l'**API non officielle** du COROS Training Hub.
> - Tes jetons d'authentification sont stockés localement dans le coffre-fort de ton système (*keyring* Windows/macOS).
> - **Ne committe jamais** tes exports CSV, ta base `cache.db`, ni aucun identifiant/fichier `.env` sur Git ou dans un notebook Google Colab public.

### Étape 1 — Installer `coros-mcp` (en dehors de ce dépôt Git)

Ouvre un terminal dans un dossier séparé (ex. `tools/` à côté du dépôt) :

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

### Étape 2 — Se connecter à son compte COROS

```bash
coros-mcp auth
```
Saisis ton **email**, ton **mot de passe** COROS et ta **région** (`eu` pour l'Europe, `us`, `asia`).

> **Bon à savoir :** `coros-mcp auth` récupère à la fois le token Web (activités, HRV, FC de repos, charge) et le token Mobile (phases de sommeil). La connexion mobile peut déconnecter l'application COROS sur ton téléphone (il suffit de t'y reconnecter ensuite). Si tu veux éviter cela dans un premier temps, utilise `coros-mcp auth-web` (le token mobile sera demandé automatiquement lors du premier appel sommeil).

### Étape 3 — Synchroniser tout l'historique dans le cache SQLite local

```bash
# Synchronise les 2 dernières années par défaut, ou précise une date de début (YYYYMMDD)
coros-mcp sync --from 20240101

# Vérifier les données stockées dans ~/.config/coros-mcp/cache.db
coros-mcp cache-status
```

### Étape 4 — Convertir le cache SQLite en CSV pour le Projet 02

Depuis la racine du dépôt `sports-data-engineering-colab`, lance le pont SQLite → CSV (qui écrit dans `../data/coros`, en dehors du dépôt Git) :

```bash
python 02_multisource_training_wellness_sql/export_coros_to_csv.py --out ../data/coros
```

Tu obtiens deux fichiers prêts à l'emploi :
- `activities.csv` (séances, distance, dénivelé, durée, FC moyenne)
- `wellness.csv` (heures de sommeil, sommeil profond, HRV nocturne, FC de repos, score sommeil)

### Étape 5 — Analyser dans Google Colab

1. Ouvre le notebook via le badge **Open in Colab** en haut de cette page.
2. Dans la cellule de configuration, passe `MODE = "custom_csv"`.
3. Exécute le notebook : Colab te proposera d'importer `activities.csv` et `wellness.csv` dans ta session temporaire (tes données restent privées et disparaissent à la fermeture de la session).

