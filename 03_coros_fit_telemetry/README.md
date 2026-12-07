# Projet 03 — Télémétrie Binaire `.FIT` (COROS), Séries Temporelles & Dérive Cardiaque

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/timothegratuze/sports-data-engineering-colab/blob/main/03_coros_fit_telemetry/03_coros_fit_telemetry.ipynb)

Troisième mini-projet du parcours Data Engineering : passer des résumés d'activités aux **données brutes haute fréquence (1 Hz — point par point)** issues d'un fichier binaire **`.fit`** (ou **`.fit.gz`**) de montre COROS ou d'un export Strava.

---

## Pipeline Data Engineering

```text
Fichier .FIT / .FIT.GZ (ou Générateur 1 Hz Démo)
   │
   ▼
[1. Bronze]  Décodage binaire (fitdecode) + Audit des pauses, trous GPS & pics capteurs
   │
   ▼
[2. Silver]  Anonymisation GPS (Privacy Zone 300m) + Resampling 1 Hz + Lissage 15s
   │
   ▼
[3. Parquet] Stockage haute fréquence (~3 900 lignes) — CSV vs Parquet
   │
   ▼
[4. Gold]    SQLite : Splits km, Zones FC, Dérive Cardiaque (Pa:Hr) & Pics 60s
```

---

## Notions Data Engineering abordées

1. **Parsing binaire (`fitdecode`)** : lire des trames `record` dans un fichier `.fit` (ou `.fit.gz` compressé) et convertir les coordonnées FIT (*semicircles* → degrés).
2. **Confidentialité (*Privacy by Design* / RGPD)** : masquer automatiquement les `300` premiers et `300` derniers mètres de trace GPS (protection du domicile / lieu de travail).
3. **Séries temporelles 1 Hz** :
   - Détection des vraies pauses (`dt > 5s`) vs micro-coupures capteurs (`≤ 5s`).
   - Rééchantillonnage à la seconde avec interpolation bornée (`limit=5`) pour ne jamais interpoler à travers une pause.
   - Lissage glissant (*rolling average* 15s) pour éliminer le bruit altimétrique et calculer le D+/D-.
4. **Analytique SQL haute fréquence (`SQLite`)** :
   - Découpage automatique par **kilomètre** (`CAST(distance_m / 1000.0 AS INT) + 1`).
   - Calcul du temps passé par **zone cardiaque (Z1–Z5)**.
   - Calcul de la **dérive cardiaque (*Aerobic Decoupling* / `Pa:Hr`)** : comparaison du facteur d'efficacité (`Vitesse / FC`) entre la 1re et la 2e moitié.
   - *Window Functions* sur **60 secondes glissantes** (`ROWS BETWEEN 59 PRECEDING AND CURRENT ROW`).

---

## Deux modes d'exécution

- **Mode Démo (`MODE = "demo"`, par défaut)** : génère une sortie 1 Hz de 65 minutes (~12 km, ~3 900 points) avec pause de 90s, micro-coupures capteurs, pics aberrants et une dérive cardiaque réaliste (~6,5 %).
- **Mode Fichier réel (`MODE = "fit_file"`)** : compatible avec n'importe quel fichier `.fit` exporté depuis **COROS Training Hub** / l'app COROS, ou `.fit.gz` issu d'un export Strava. Sur Google Colab, importe ton fichier directement dans la session temporaire (rien n'est jamais envoyé sur Git).
