# Projet 03 — Télémétrie binaire `.fit` (COROS), séries temporelles et dérive cardiaque

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/timothegratuze/sports-data-engineering-colab/blob/main/03_coros_fit_telemetry/03_coros_fit_telemetry.ipynb)

Traitement des **données capteur haute fréquence (1 Hz, une ligne par seconde)** issues d'un fichier binaire **`.fit`** (ou **`.fit.gz`**) de montre COROS ou d'export Strava, jusqu'à des indicateurs de performance calculés en SQL.

![Dashboard projet 03](../docs/img/p03_dashboard.png)

---

## Pipeline

```text
Fichier .FIT / .FIT.GZ (ou générateur 1 Hz démo)
   │
   ▼
[1. Bronze]  Décodage binaire (fitdecode) + audit des pauses, trous GPS & pics capteurs
   │
   ▼
[2. Silver]  Anonymisation GPS (privacy zone 300 m) + resampling 1 Hz + lissage 15 s
   │
   ▼
[3. Parquet] Stockage haute fréquence (~3 900 lignes) — CSV vs Parquet
   │
   ▼
[4. Gold]    SQLite : splits km, zones FC, dérive cardiaque (Pa:Hr) & pics 60 s
```

---

## Points techniques

1. **Décodage binaire (`fitdecode`)** : lecture des trames `record` d'un `.fit` (ou `.fit.gz`) et conversion des coordonnées FIT (*semicircles* → degrés).
2. **Privacy by design (RGPD)** : masquage automatique des 300 premiers et 300 derniers mètres de trace GPS (domicile, lieu de travail).
3. **Séries temporelles 1 Hz** :
   - distinction des vraies pauses (`dt > 5 s`) et des micro-coupures capteurs (`≤ 5 s`) ;
   - rééchantillonnage à la seconde avec interpolation bornée (`limit=5`) pour ne jamais interpoler à travers une pause ;
   - moyenne glissante sur 15 s pour éliminer le bruit altimétrique et calculer le D+ / D-.
4. **Analytique SQL haute fréquence (`SQLite`)** :
   - découpage par **kilomètre** (`CAST(distance_m / 1000.0 AS INT) + 1`) ;
   - temps passé par **zone cardiaque (Z1–Z5)** ;
   - **dérive cardiaque (*aerobic decoupling* / `Pa:Hr`)** : facteur d'efficacité (`vitesse / FC`) de la 1re moitié comparé à celui de la 2e ;
   - window functions sur **60 secondes glissantes** (`ROWS BETWEEN 59 PRECEDING AND CURRENT ROW`).

## Résultats (mode démo)

- 3 900 points, 12,17 km, D+ lissé de 231 m.
- 192 points GPS masqués par la privacy zone.
- Dérive cardiaque de 3,2 %.
- Parquet 52 % plus léger que le CSV (216 Ko contre 446 Ko).

---

## Modes d'exécution

- **Démo (`MODE = "demo"`, par défaut)** : génère une sortie 1 Hz de 65 minutes (~12 km, ~3 900 points) avec une pause de 90 s, des micro-coupures capteurs, des pics aberrants et une dérive cardiaque réaliste (~3 %).
- **Fichier réel (`MODE = "fit_file"`)** : tout fichier `.fit` exporté depuis **COROS Training Hub** ou l'app COROS, ou `.fit.gz` issu d'un export Strava. Sur Google Colab, le fichier est importé dans la session temporaire ; rien n'est envoyé sur Git.
