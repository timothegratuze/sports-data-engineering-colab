"""Lecture du cache SQLite de l'outil communautaire `cygnusb/coros-mcp` (activités, sommeil, HRV).

Le cache (~/.config/coros-mcp/cache.db par défaut) contient des tables `activities`, `daily_records`
et `sleep_records` dont la colonne `data` est un document JSON. Ce module les aplatit en deux
DataFrames au contrat de colonnes des exports Strava (activités) et bien-être (wellness).
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path

import pandas as pd

DEFAULT_COROS_DB = Path.home() / ".config" / "coros-mcp" / "cache.db"

# Codes sport COROS -> libellés Strava reconnus par sportsde.strava.normalize_sport
COROS_SPORT_TO_STRAVA_TYPE: dict[int, str] = {
    100: "Run",
    102: "Trail Run",
    103: "Run",
    104: "Hike",
    200: "Ride",
    201: "Virtual Ride",
    202: "E-Bike Ride",
    203: "Gravel Ride",
    204: "Mountain Bike Ride",
    300: "Swim",
    301: "Swim",
    400: "Strength",
    1006: "Padel",
    9807: "Ride",
    9904: "Squash",
}

ACTIVITY_COLUMNS = [
    "Activity ID",
    "Activity Date",
    "Activity Name",
    "Activity Type",
    "Moving Time",
    "Elapsed Time",
    "Distance",
    "Elevation Gain",
    "Average Heart Rate",
    "Training Load",
]
WELLNESS_COLUMNS = [
    "date",
    "sleep_hours",
    "deep_sleep_min",
    "hrv_ms",
    "resting_hr",
    "sleep_score",
    "rem_sleep_min",
    "light_sleep_min",
    "awake_min",
    "sleep_avg_hr",
]


def parse_coros_date_key(raw_date: str | None) -> str | None:
    """Convertit 'YYYYMMDD' ou 'YYYY-MM-DD...' en 'YYYY-MM-DD' (None si illisible)."""
    if not raw_date:
        return None
    s = str(raw_date).strip()
    if len(s) == 8 and s.isdigit():
        return f"{s[:4]}-{s[4:6]}-{s[6:8]}"
    if len(s) >= 10 and s[4] == "-" and s[7] == "-":
        return s[:10]
    return None


def parse_activity_datetime(start_time: str | None, start_day: str | None) -> str:
    """Convertit start_time (Unix s / ms ou YYYYMMDDHHMMSS) en 'YYYY-MM-DD HH:MM:SS'.

    À défaut, utilise start_day à 08:00:00 ; chaîne vide si aucune date exploitable.
    """
    if start_time:
        s = str(start_time).strip()
        if s.isdigit():
            ts = int(s) / 1000.0 if len(s) == 13 else float(s) if len(s) == 10 else None
            if ts is not None:
                return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
        if len(s) >= 14 and s[:14].isdigit():
            return f"{s[:4]}-{s[4:6]}-{s[6:8]} {s[8:10]}:{s[10:12]}:{s[12:14]}"
    day_iso = parse_coros_date_key(start_day)
    return f"{day_iso} 08:00:00" if day_iso else ""


def map_sport_type(sport_type: int | None, sport_name: str | None) -> str:
    """Code sport COROS (ou nom libre) -> libellé de type d'activité Strava."""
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


def _connect(db_path: Path) -> sqlite3.Connection:
    db_path = Path(db_path)
    if not db_path.exists():
        raise FileNotFoundError(
            f"Base SQLite coros-mcp introuvable : {db_path}\n"
            "Exécuter d'abord `coros-mcp auth` puis `coros-mcp sync`."
        )
    con = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def read_coros_activities(db_path: Path = DEFAULT_COROS_DB) -> pd.DataFrame:
    """Une ligne par activité, colonnes `ACTIVITY_COLUMNS` (valeurs manquantes = chaîne vide)."""
    con = _connect(db_path)
    try:
        rows = con.execute(
            "SELECT activity_id, start_day, data FROM activities ORDER BY start_day ASC"
        ).fetchall()
    finally:
        con.close()

    out: list[list[object]] = []
    for row in rows:
        payload = json.loads(row["data"])
        dist_m = payload.get("distance_meters")
        dist_km = round(float(dist_m) / 1000.0, 3) if dist_m is not None else 0.0
        dur_s = payload.get("duration_seconds")
        elev = payload.get("elevation_gain")
        avg_hr = payload.get("avg_hr")
        training_load = payload.get("training_load")
        sport_label = map_sport_type(payload.get("sport_type"), payload.get("sport_name"))
        name = (payload.get("name") or sport_label or "Séance COROS").strip()
        out.append([
            payload.get("activity_id") or row["activity_id"],
            parse_activity_datetime(payload.get("start_time"), row["start_day"]),
            name,
            sport_label,
            dur_s if dur_s is not None else "",
            dur_s if dur_s is not None else "",
            dist_km,
            elev if elev is not None else 0,
            avg_hr if avg_hr is not None and avg_hr > 0 else "",
            training_load if training_load is not None and training_load > 0 else "",
        ])
    return pd.DataFrame(out, columns=ACTIVITY_COLUMNS, dtype=object)


def read_coros_wellness(db_path: Path = DEFAULT_COROS_DB) -> pd.DataFrame:
    """Une ligne par jour (fusion daily_records + sleep_records), colonnes `WELLNESS_COLUMNS`."""
    con = _connect(db_path)
    try:
        daily_rows = con.execute("SELECT date, data FROM daily_records ORDER BY date ASC").fetchall()
        sleep_rows = con.execute("SELECT date, data FROM sleep_records ORDER BY date ASC").fetchall()
    finally:
        con.close()

    daily_by_date: dict[str, dict] = {}
    for row in daily_rows:
        iso_d = parse_coros_date_key(row["date"])
        if iso_d:
            daily_by_date[iso_d] = json.loads(row["data"])
    sleep_by_date: dict[str, dict] = {}
    for row in sleep_rows:
        iso_d = parse_coros_date_key(row["date"])
        if iso_d:
            sleep_by_date[iso_d] = json.loads(row["data"])

    out: list[list[object]] = []
    for d in sorted(set(daily_by_date) | set(sleep_by_date)):
        daily = daily_by_date.get(d, {})
        sleep = sleep_by_date.get(d, {})
        phases = sleep.get("phases") or {}

        total_min = sleep.get("total_duration_minutes")
        sleep_hours = round(total_min / 60.0, 2) if total_min is not None and total_min > 0 else ""
        deep_min = phases.get("deep_minutes")
        rem_min = phases.get("rem_minutes")
        light_min = phases.get("light_minutes")
        awake_min = phases.get("awake_minutes")
        hrv_val = daily.get("avg_sleep_hrv")
        rhr = daily.get("test_rhr") if daily.get("test_rhr") is not None else daily.get("rhr")
        score = sleep.get("quality_score")
        sleep_avg_hr = sleep.get("avg_hr")

        out.append([
            d,
            sleep_hours,
            deep_min if deep_min is not None else "",
            hrv_val if hrv_val is not None and hrv_val > 0 else "",
            rhr if rhr is not None and rhr > 0 else "",
            score if score is not None and score > 0 else "",
            rem_min if rem_min is not None else "",
            light_min if light_min is not None else "",
            awake_min if awake_min is not None else "",
            sleep_avg_hr if sleep_avg_hr is not None and sleep_avg_hr > 0 else "",
        ])
    return pd.DataFrame(out, columns=WELLNESS_COLUMNS, dtype=object)
