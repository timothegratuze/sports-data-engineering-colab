"""Générateurs de données démo synthétiques (exports Strava / bien-être avec défauts de qualité volontaires).

Les fonctions `generate_demo_sources` (projet 02) et `generate_demo_2y_activities` (projets 04 et 05)
sont reprises telles quelles des notebooks : mêmes graines, mêmes sorties.
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import pandas as pd

FRENCH_MONTHS_SHORT = [
    "janv.", "févr.", "mars", "avr.", "mai", "juin",
    "juil.", "août", "sept.", "oct.", "nov.", "déc."
]


def generate_demo_sources(work_dir: Path, n_days: int = 180, seed: int = 42) -> tuple[Path, Path]:
    """Génère deux CSV Bronze (activités + sommeil/HRV) sur 180 jours avec pièges Data Eng."""
    rng = np.random.default_rng(seed)
    start_day = pd.Timestamp("2026-06-01")
    days = [start_day + pd.Timedelta(days=i) for i in range(n_days)]

    # 1) Planification réaliste d'entraînement (~150 séances avec ~14 jours bi-quotidiens)
    daily_plans = []
    double_indices = set(rng.choice(range(n_days), size=14, replace=False))
    rest_indices = set(rng.choice([i for i in range(n_days) if i not in double_indices], size=45, replace=False))

    for i in range(n_days):
        if i in rest_indices:
            daily_plans.append([])
        elif i in double_indices:
            daily_plans.append(["Cycling", "Running"])
        else:
            daily_plans.append([str(rng.choice(["Running", "Trail", "Cycling", "Strength"], p=[0.42, 0.20, 0.23, 0.15]))])

    # 2) Génération des nuits (wellness) en tenant compte de la charge de la veille (J-1)
    # On estime d'abord la charge de chaque jour pour injecter une corrélation physiologique propre
    act_rows = []
    daily_effort = np.zeros(n_days)
    daily_last_hour = np.full(n_days, np.nan)
    act_id_counter = 31000000000

    for i, day in enumerate(days):
        for slot_idx, sport in enumerate(daily_plans[i]):
            if len(daily_plans[i]) >= 2:
                hour = int(rng.choice([7, 8])) if slot_idx == 0 else int(rng.choice([18, 19, 20]))
            else:
                slot_band = str(rng.choice(["morning", "afternoon", "evening", "late"], p=[0.35, 0.25, 0.25, 0.15]))
                if slot_band == "morning":
                    hour = int(rng.integers(7, 11))
                elif slot_band == "afternoon":
                    hour = int(rng.integers(12, 17))
                elif slot_band == "evening":
                    hour = int(rng.integers(18, 20))
                else:
                    hour = int(rng.integers(20, 22))
            minute = int(rng.integers(0, 45))
            ts = day + pd.Timedelta(hours=hour, minutes=minute)
            hour_dec = hour + minute / 60.0
            daily_last_hour[i] = hour_dec if np.isnan(daily_last_hour[i]) else max(daily_last_hour[i], hour_dec)
            date_str = f"{ts.day} {FRENCH_MONTHS_SHORT[ts.month - 1]} {ts.year}, {ts.strftime('%H:%M:%S')}"

            if sport == "Running":
                dist_km = float(np.round(rng.uniform(6.0, 20.0), 2))
                elev_m = float(np.round(rng.uniform(25, 190), 1))
                moving_s = int(dist_km * rng.uniform(275, 360))
                base_hr = float(rng.uniform(140, 168))
                raw_sport = "Course à pied"
                name = str(rng.choice(["Footing", "Sortie tempo", "Fractionné", "Endurance"]))
            elif sport == "Trail":
                dist_km = float(np.round(rng.uniform(10.0, 32.0), 2))
                elev_m = float(np.round(dist_km * rng.uniform(35, 65), 1))
                moving_s = int(dist_km * rng.uniform(370, 490) + elev_m * 0.5)
                base_hr = float(rng.uniform(144, 170))
                raw_sport = "Trail"
                name = str(rng.choice(["Trail forêt", "Crêtes", "Sortie D+"]))
            elif sport == "Cycling":
                dist_km = float(np.round(rng.uniform(25.0, 90.0), 2))
                elev_m = float(np.round(dist_km * rng.uniform(7, 18), 1))
                moving_s = int((dist_km / rng.uniform(23.0, 31.0)) * 3600)
                base_hr = float(rng.uniform(128, 158))
                raw_sport = "Vélo"
                name = str(rng.choice(["Vélo route", "Boucle récup", "Sortie longue vélo"]))
            else:
                dist_km = 0.0
                elev_m = 0.0
                moving_s = int(rng.uniform(45, 65) * 60)
                base_hr = float(rng.uniform(102, 120))
                raw_sport = "Musculation"
                name = str(rng.choice(["Musculation", "Renfo bas du corps", "Renfo haut du corps"]))

            km_eff = dist_km + elev_m / 100.0
            daily_effort[i] += km_eff
            act_rows.append({
                "day_idx": i,
                "ID de l'activité": act_id_counter,
                "Date de l'activité": date_str,
                "Nom de l'activité": name,
                "Type d'activité": raw_sport,
                "Temps écoulé": moving_s + int(rng.integers(30, 300)),
                "Durée de déplacement": moving_s,
                "Distance": f"{dist_km:.2f}".replace(".", ","),
                "Distance_m": round(dist_km * 1000.0, 1),
                "Dénivelé positif": elev_m,
                "base_hr": base_hr,
            })
            act_id_counter += 1

    # Génération du sommeil & HRV influencés par la charge de J-1
    wellness_rows = []
    missing_nights = set(rng.choice(range(n_days), size=10, replace=False))
    sleep_by_day = {}

    for i, day in enumerate(days):
        prev_effort = daily_effort[i - 1] if i > 0 else 0.0
        prev_last_hour = daily_last_hour[i - 1] if i > 0 else np.nan
        sleep_penalty = 0.0
        late_hrv_penalty = 0.0
        late_rhr_bump = 0.0
        deep_ratio_penalty = 0.0
        if not np.isnan(prev_last_hour):
            if prev_last_hour >= 20.0:
                sleep_penalty = float(rng.uniform(0.35, 0.70))
                late_hrv_penalty = float(rng.uniform(3.0, 6.0))
                late_rhr_bump = float(rng.uniform(1.0, 2.0))
                deep_ratio_penalty = 0.03
            elif prev_last_hour >= 18.0:
                sleep_penalty = float(rng.uniform(0.10, 0.25))
                late_hrv_penalty = float(rng.uniform(1.0, 3.0))

        sleep_h = float(np.round(np.clip(rng.normal(7.35, 0.75) - sleep_penalty, 5.1, 9.4), 2))
        sleep_by_day[i] = sleep_h

        if i in missing_nights:
            continue

        # Impact physiologique de la charge J-1 sur la HRV et la FC de repos
        hrv_penalty = late_hrv_penalty
        rhr_bump = late_rhr_bump
        if prev_effort >= 25:
            hrv_penalty += float(rng.uniform(8.0, 15.0))
            rhr_bump += float(rng.uniform(2.5, 5.0))
        elif prev_effort >= 15:
            hrv_penalty += float(rng.uniform(3.0, 7.0))
            rhr_bump += float(rng.uniform(1.0, 2.5))

        if sleep_h < 6.5:
            hrv_penalty += 5.0
            rhr_bump += 2.0

        hrv_ms = float(np.round(np.clip(rng.normal(68.0, 6.0) - hrv_penalty, 30.0, 110.0), 1))
        resting_hr = float(np.round(np.clip(rng.normal(48.0, 2.5) + rhr_bump, 38.0, 72.0), 0))
        deep_min = int(
            np.clip(sleep_h * 60 * rng.uniform(0.16 - deep_ratio_penalty, 0.24 - deep_ratio_penalty), 35, 160)
        )
        sleep_score = int(np.clip((sleep_h / 8.0) * 85 + rng.normal(0, 6), 45, 98))
        rem_min = int(
            np.clip(sleep_h * 60 * rng.uniform(0.18 - deep_ratio_penalty, 0.26 - deep_ratio_penalty), 40, 180)
        )
        awake_min = int(rng.integers(10, 36))
        light_min = max(30, int(round(sleep_h * 60)) - deep_min - rem_min)
        sleep_avg_hr = float(round(resting_hr + float(rng.integers(1, 5)), 0))

        wellness_rows.append([
            day.strftime("%Y-%m-%d"),
            sleep_h,
            deep_min,
            hrv_ms,
            resting_hr,
            sleep_score,
            rem_min,
            light_min,
            awake_min,
            sleep_avg_hr,
        ])

    # Répercuter une légère dérive cardiaque (+6 à +9 bpm) les jours de petit sommeil (< 6.5h)
    final_act_rows = []
    for row in act_rows:
        day_sleep = sleep_by_day.get(row["day_idx"], 7.5)
        hr_shift = float(rng.uniform(6.0, 9.5)) if day_sleep < 6.5 else 0.0
        avg_hr = round(min(row["base_hr"] + hr_shift, 195.0), 0)
        final_act_rows.append([
            row["ID de l'activité"],
            row["Date de l'activité"],
            row["Nom de l'activité"],
            row["Type d'activité"],
            row["Temps écoulé"],
            row["Distance"],
            row["Durée de déplacement"],
            row["Distance_m"],
            row["Dénivelé positif"],
            avg_hr,
        ])

    # Pièges Bronze dans activities : 2 doublons + 1 distance nulle
    final_act_rows.extend([final_act_rows[3], final_act_rows[20]])
    final_act_rows.append([act_id_counter + 1, "15 oct. 2026, 08:00:00", "Fausse manip", "Course à pied", 60, "0,00", 45, 0.0, 0.0, 95])

    # Pièges Bronze dans wellness : 2 doublons de date + 2 valeurs aberrantes
    wellness_rows.extend([wellness_rows[10], wellness_rows[40]])
    wellness_rows.append(["2026-08-12", 19.5, 90, 64.0, 49, 85, 110, 260, 20, 51])   # 19.5h de sommeil -> aberrant
    wellness_rows.append(["2026-09-03", 7.2, 85, -5.0, 50, 78, 95, 252, 18, 52])     # HRV négative -> aberrant

    act_headers = [
        "ID de l'activité", "Date de l'activité", "Nom de l'activité", "Type d'activité",
        "Temps écoulé", "Distance", "Durée de déplacement", "Distance", "Dénivelé positif",
        "Fréquence cardiaque moyenne",
    ]
    well_headers = [
        "date", "sleep_hours", "deep_sleep_min", "hrv_ms", "resting_hr", "sleep_score",
        "rem_sleep_min", "light_sleep_min", "awake_min", "sleep_avg_hr",
    ]

    act_path = work_dir / "bronze_activities.csv"
    well_path = work_dir / "bronze_wellness.csv"

    with open(act_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(act_headers)
        w.writerows(final_act_rows)

    with open(well_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(well_headers)
        w.writerows(wellness_rows)

    return act_path, well_path


def generate_demo_2y_activities(output_path: Path, seed: int = 42) -> Path:
    """Génère 2 ans (2025-2026) d'entraînement périodisé multi-sports."""
    rng = np.random.default_rng(seed)
    start_day = pd.Timestamp("2025-01-01")
    end_day = pd.Timestamp("2026-12-01")
    all_days = pd.date_range(start_day, end_day, freq="D")

    rows = []
    act_id = 41000000000

    for day in all_days:
        m = day.month
        # Modulation saisonnière réaliste de la fréquence & de l'intensité
        if m in (5,) and day.day >= 18:
            # Affûtage pré-compétition fin mai
            train_prob, vol_mult, hr_bias = 0.40, 0.55, -6.0
        elif m in (6,) and day.day <= 10:
            # Récupération post-course début juin
            train_prob, vol_mult, hr_bias = 0.35, 0.50, -8.0
        elif m in (7, 8):
            # Bloc Trail estival (grosse charge + dénivelé -> pic ACWR)
            train_prob, vol_mult, hr_bias = 0.72, 1.35, 5.0
        elif m in (3, 4, 9, 10):
            # Période de développement printemps / automne
            train_prob, vol_mult, hr_bias = 0.65, 1.10, 3.0
        else:
            # Foncier hivernal
            train_prob, vol_mult, hr_bias = 0.52, 0.85, -3.0

        if rng.random() > train_prob:
            continue

        # Choix du sport selon la saison
        if m in (7, 8):
            sport = str(rng.choice(["Course à pied", "Trail", "Vélo"], p=[0.30, 0.45, 0.25]))
        else:
            sport = str(rng.choice(["Course à pied", "Trail", "Vélo"], p=[0.50, 0.20, 0.30]))

        if sport == "Course à pied":
            dist_km = round(float(rng.uniform(7.0, 21.0) * vol_mult), 2)
            moving_s = int(dist_km * rng.uniform(270, 345))
            elev_m = round(float(rng.uniform(25, 180)), 1)
            avg_hr = round(float(np.clip(rng.normal(152 + hr_bias, 8), 125, 182)), 0)
            name = str(rng.choice(["Footing", "Sortie seuil", "VMA", "Sortie longue"]))
        elif sport == "Trail":
            dist_km = round(float(rng.uniform(11.0, 32.0) * vol_mult), 2)
            elev_m = round(float(dist_km * rng.uniform(35, 65)), 1)
            moving_s = int(dist_km * rng.uniform(360, 470) + elev_m * 0.5)
            avg_hr = round(float(np.clip(rng.normal(155 + hr_bias, 7), 128, 182)), 0)
            name = str(rng.choice(["Trail montagne", "Sortie D+", "Crêtes"]))
        else:
            dist_km = round(float(rng.uniform(28.0, 90.0) * vol_mult), 2)
            elev_m = round(float(dist_km * rng.uniform(8, 20)), 1)
            moving_s = int((dist_km / rng.uniform(24.0, 31.0)) * 3600)
            avg_hr = round(float(np.clip(rng.normal(142 + hr_bias, 9), 115, 174)), 0)
            name = str(rng.choice(["Vélo route", "Endurance vélo", "Col"]))

        ts = day + pd.Timedelta(hours=int(rng.integers(7, 19)), minutes=int(rng.integers(0, 55)))
        rows.append([
            act_id,
            ts.strftime("%Y-%m-%d %H:%M:%S"),
            name,
            sport,
            moving_s,
            dist_km,
            elev_m,
            avg_hr if rng.random() > 0.05 else "",
        ])
        act_id += 1

    # Pièges Bronze classiques : 2 doublons + 1 distance nulle
    rows.extend([rows[10], rows[50]])
    rows.append([act_id + 1, "2026-10-12 08:00:00", "Erreur montre", "Course à pied", 60, 0.0, 0.0, 100])

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "Activity ID", "Activity Date", "Activity Name", "Activity Type",
            "Moving Time", "Distance", "Elevation Gain", "Average Heart Rate",
        ])
        w.writerows(rows)

    return output_path


WELLNESS_HEADERS = ["date", "sleep_hours", "deep_sleep_min", "hrv_ms", "resting_hr", "sleep_score"]


def generate_demo_wellness(activities_csv: Path, output_path: Path, seed: int = 42) -> Path:
    """Génère un export bien-être (sommeil, HRV, FC de repos) corrélé à la charge d'un export d'activités.

    Même modèle physiologique que `generate_demo_sources` : la HRV baisse et la FC de repos monte
    après une grosse charge la veille (J-1) ou une nuit courte. Couvre chaque jour entre la première
    et la dernière activité, avec des défauts volontaires : ~3 % de nuits manquantes, 2 dates en
    double et 2 valeurs aberrantes. Format identique à `wellness.csv` de `export_coros_to_csv.py`.
    """
    rng = np.random.default_rng(seed)
    act = pd.read_csv(activities_csv)
    day = pd.to_datetime(act["Activity Date"], errors="coerce").dt.normalize()
    km_effort = pd.to_numeric(act["Distance"], errors="coerce").fillna(0.0) + (
        pd.to_numeric(act["Elevation Gain"], errors="coerce").fillna(0.0) / 100.0
    )
    daily_effort = km_effort.groupby(day).sum()
    days = pd.date_range(daily_effort.index.min(), daily_effort.index.max(), freq="D")
    daily_effort = daily_effort.reindex(days, fill_value=0.0)

    n_days = len(days)
    missing_nights = set(rng.choice(range(n_days), size=max(1, n_days // 33), replace=False))
    rows = []
    for i, d in enumerate(days):
        prev_effort = float(daily_effort.iloc[i - 1]) if i > 0 else 0.0
        sleep_h = float(np.round(np.clip(rng.normal(7.35, 0.75), 5.1, 9.4), 2))
        if i in missing_nights:
            continue

        hrv_penalty = 0.0
        rhr_bump = 0.0
        if prev_effort >= 25:
            hrv_penalty = float(rng.uniform(8.0, 15.0))
            rhr_bump = float(rng.uniform(2.5, 5.0))
        elif prev_effort >= 15:
            hrv_penalty = float(rng.uniform(3.0, 7.0))
            rhr_bump = float(rng.uniform(1.0, 2.5))
        if sleep_h < 6.5:
            hrv_penalty += 5.0
            rhr_bump += 2.0

        rows.append([
            d.strftime("%Y-%m-%d"),
            sleep_h,
            int(np.clip(sleep_h * 60 * rng.uniform(0.16, 0.24), 35, 160)),
            float(np.round(np.clip(rng.normal(68.0, 6.0) - hrv_penalty, 30.0, 110.0), 1)),
            float(np.round(np.clip(rng.normal(48.0, 2.5) + rhr_bump, 38.0, 72.0), 0)),
            int(np.clip((sleep_h / 8.0) * 85 + rng.normal(0, 6), 45, 98)),
        ])

    # Défauts Bronze : 2 dates en double + 2 valeurs physiologiquement impossibles
    rows.extend([rows[10], rows[len(rows) // 2]])
    rows.append([rows[30][0], 19.5, 90, 64.0, 49, 85])  # 19,5 h de sommeil
    rows.append([rows[60][0], 7.2, 85, -5.0, 50, 78])   # HRV négative

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(WELLNESS_HEADERS)
        w.writerows(rows)
    return output_path


def generate_demo_platform_sources(out_dir: Path, seed: int = 42) -> tuple[Path, Path]:
    """Sources démo du projet 05 : 2 ans d'activités périodisées + bien-être corrélé à la charge."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    act_path = generate_demo_2y_activities(out_dir / "activities.csv", seed=seed)
    well_path = generate_demo_wellness(act_path, out_dir / "wellness.csv", seed=seed)
    return act_path, well_path
