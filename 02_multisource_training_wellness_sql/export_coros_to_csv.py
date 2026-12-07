"""Pont SQLite -> CSV pour le Projet 02 (export depuis le cache local coros-mcp).

Lit la base SQLite créée par l'outil communautaire `cygnusb/coros-mcp`
(~/.config/coros-mcp/cache.db par défaut) et génère deux fichiers CSV propres
directement compatibles avec le mode `custom_csv` du notebook 02 :
  - activities.csv
  - wellness.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import sqlite3
from datetime import datetime
from pathlib import Path

DEFAULT_COROS_DB = Path.home() / ".config" / "coros-mcp" / "cache.db"

# Conversion des codes/noms COROS vers les libellés standards attendus par clean_activities
COROS_SPORT_TO_STRAVA_TYPE: dict[int, str] = {
    100: "Run",
    102: "Trail Run",
    103: "Run",
    104: "Hike",
    200: "Ride",
    201: "Virtual Ride",
    203: "Gravel Ride",
    204: "Mountain Bike Ride",
    9807: "Ride",
}


def _parse_coros_date_key(raw_date: str | None) -> str | None:
    """Convertit 'YYYYMMDD' ou 'YYYY-MM-DD' en 'YYYY-MM-DD'."""
    if not raw_date:
        return None
    s = str(raw_date).strip()
    if len(s) == 8 and s.isdigit():
        return f"{s[:4]}-{s[4:6]}-{s[6:8]}"
    if len(s) >= 10 and s[4] == "-" and s[7] == "-":
        return s[:10]
    return None


def _parse_activity_datetime(start_time: str | None, start_day: str | None) -> str:
    """Convertit start_time (Unix sec/ms ou YYYYMMDD...) en 'YYYY-MM-DD HH:MM:SS'."""
    if start_time:
        s = str(start_time).strip()
        if s.isdigit():
            ts = int(s) / 1000.0 if len(s) == 13 else float(s) if len(s) == 10 else None
            if ts is not None:
                return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
        if len(s) >= 14 and s[:14].isdigit():
            return f"{s[:4]}-{s[4:6]}-{s[6:8]} {s[8:10]}:{s[10:12]}:{s[12:14]}"
    day_iso = _parse_coros_date_key(start_day)
    return f"{day_iso} 08:00:00" if day_iso else ""


def _map_sport_type(sport_type: int | None, sport_name: str | None) -> str:
    if sport_type in COROS_SPORT_TO_STRAVA_TYPE:
        return COROS_SPORT_TO_STRAVA_TYPE[sport_type]
    if sport_name:
        lower = sport_name.strip().lower()
        if "trail" in lower:
            return "Trail Run"
        if "run" in lower:
            return "Run"
        if any(k in lower for k in ("bike", "cycling", "mtb", "gravel", "vélo")):
            return "Ride"
        return sport_name.strip()
    return f"Sport {sport_type}" if sport_type is not None else "Other"


def export_coros_cache(db_path: Path, out_dir: Path) -> tuple[int, int]:
    """Extrait les tables SQLite de coros-mcp vers activities.csv et wellness.csv."""
    if not db_path.exists():
        raise FileNotFoundError(
            f"Base SQLite coros-mcp introuvable : {db_path}\n"
            "Exécute d'abord `coros-mcp auth` puis `coros-mcp sync`."
        )

    out_dir.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row

    try:
        # 1. Activités
        act_rows = con.execute(
            "SELECT activity_id, start_day, data FROM activities ORDER BY start_day ASC"
        ).fetchall()

        activities_out: list[list[object]] = []
        for row in act_rows:
            payload = json.loads(row["data"])
            dist_m = payload.get("distance_meters")
            dist_km = round(float(dist_m) / 1000.0, 3) if dist_m is not None else 0.0
            dur_s = payload.get("duration_seconds")
            elev = payload.get("elevation_gain")
            avg_hr = payload.get("avg_hr")
            sport_label = _map_sport_type(payload.get("sport_type"), payload.get("sport_name"))
            dt_str = _parse_activity_datetime(payload.get("start_time"), row["start_day"])
            name = (payload.get("name") or sport_label or "Séance COROS").strip()

            activities_out.append([
                payload.get("activity_id") or row["activity_id"],
                dt_str,
                name,
                sport_label,
                dur_s if dur_s is not None else "",
                dur_s if dur_s is not None else "",
                dist_km,
                elev if elev is not None else 0,
                avg_hr if avg_hr is not None and avg_hr > 0 else "",
            ])

        act_csv = out_dir / "activities.csv"
        with open(act_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "Activity ID",
                "Activity Date",
                "Activity Name",
                "Activity Type",
                "Moving Time",
                "Elapsed Time",
                "Distance",
                "Elevation Gain",
                "Average Heart Rate",
            ])
            writer.writerows(activities_out)

        # 2. Wellness (fusion daily_records + sleep_records par date)
        daily_by_date: dict[str, dict] = {}
        for row in con.execute("SELECT date, data FROM daily_records ORDER BY date ASC").fetchall():
            iso_d = _parse_coros_date_key(row["date"])
            if iso_d:
                daily_by_date[iso_d] = json.loads(row["data"])

        sleep_by_date: dict[str, dict] = {}
        for row in con.execute("SELECT date, data FROM sleep_records ORDER BY date ASC").fetchall():
            iso_d = _parse_coros_date_key(row["date"])
            if iso_d:
                sleep_by_date[iso_d] = json.loads(row["data"])

        all_dates = sorted(set(daily_by_date) | set(sleep_by_date))
        wellness_out: list[list[object]] = []
        for d in all_dates:
            daily = daily_by_date.get(d, {})
            sleep = sleep_by_date.get(d, {})
            phases = sleep.get("phases") or {}

            total_min = sleep.get("total_duration_minutes")
            sleep_hours = round(total_min / 60.0, 2) if total_min is not None and total_min > 0 else ""
            deep_min = phases.get("deep_minutes")
            deep_val = deep_min if deep_min is not None else ""

            hrv_val = daily.get("avg_sleep_hrv")
            rhr = daily.get("test_rhr") if daily.get("test_rhr") is not None else daily.get("rhr")
            score = sleep.get("quality_score")
            score_val = score if score is not None and score > 0 else ""

            wellness_out.append([
                d,
                sleep_hours,
                deep_val,
                hrv_val if hrv_val is not None and hrv_val > 0 else "",
                rhr if rhr is not None and rhr > 0 else "",
                score_val,
            ])

        well_csv = out_dir / "wellness.csv"
        with open(well_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "date",
                "sleep_hours",
                "deep_sleep_min",
                "hrv_ms",
                "resting_hr",
                "sleep_score",
            ])
            writer.writerows(wellness_out)

        print(f"Export terminé vers : {out_dir.resolve()}")
        print(f"  - activities.csv : {len(activities_out)} séances")
        if all_dates:
            print(f"  - wellness.csv   : {len(wellness_out)} jours ({all_dates[0]} -> {all_dates[-1]})")
        else:
            print(f"  - wellness.csv   : 0 jour")

        return len(activities_out), len(wellness_out)
    finally:
        con.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Exporte le cache SQLite coros-mcp vers activities.csv et wellness.csv."
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_COROS_DB,
        help=f"Chemin vers cache.db de coros-mcp (défaut : {DEFAULT_COROS_DB})",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("data/coros"),
        help="Dossier de sortie pour activities.csv et wellness.csv (défaut : data/coros)",
    )
    args = parser.parse_args()
    export_coros_cache(args.db, args.out)


if __name__ == "__main__":
    main()
