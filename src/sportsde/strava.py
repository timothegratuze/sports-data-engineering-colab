"""Normalisation des exports d'activités Strava (FR / EN), y compris les séances COROS synchronisées."""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

FR_TO_EN_MONTHS: dict[str, str] = {
    "janvier": "Jan", "janv.": "Jan", "janv": "Jan",
    "février": "Feb", "févr.": "Feb", "févr": "Feb", "fevr.": "Feb", "fevr": "Feb",
    "mars": "Mar",
    "avril": "Apr", "avr.": "Apr", "avr": "Apr",
    "mai": "May",
    "juin": "Jun",
    "juillet": "Jul", "juil.": "Jul", "juil": "Jul",
    "août": "Aug", "aout": "Aug",
    "septembre": "Sep", "sept.": "Sep", "sept": "Sep",
    "octobre": "Oct", "oct.": "Oct", "oct": "Oct",
    "novembre": "Nov", "nov.": "Nov", "nov": "Nov",
    "décembre": "Dec", "déc.": "Dec", "déc": "Dec", "dec.": "Dec", "dec": "Dec",
}

# Les clés les plus longues d'abord, pour que "janvier" passe avant "janv".
MONTH_REGEX = re.compile(
    r"\b(" + "|".join(re.escape(k) for k in sorted(FR_TO_EN_MONTHS, key=len, reverse=True)) + r")",
    flags=re.IGNORECASE,
)

TRAIL_TYPES = {"trail", "trail run", "course sur sentier"}
RUN_TYPES = {"course à pied", "run", "running"}
CYCLING_TYPES = {
    "vélo", "ride", "virtual ride", "vélo virtuel",
    "gravel ride", "mountain bike ride", "vtt", "cycling",
}
DETAILED_CYCLING_TYPES = CYCLING_TYPES | {"e-bike ride", "vélo électrique", "sport 202"}
STRENGTH_TYPES = {"strength", "weight training", "musculation", "entraînement aux poids", "workout", "gym"}
SWIMMING_TYPES = {"swim", "swimming", "natation", "sport 300", "sport 301"}
HIKING_TYPES = {"hike", "hiking", "randonnée", "walk", "marche"}
RACKET_TYPES = {"padel", "squash", "tennis", "badminton", "sport 1006", "sport 9904"}
CARDIO_TYPES = {"cardio", "hiit", "rowing", "aviron", "elliptical"}

NO_DISTANCE_SPORTS: frozenset[str] = frozenset({"Strength", "Cardio", "Racket", "Other"})


def parse_strava_date(series: pd.Series) -> pd.Series:
    """Convertit une série de dates Strava FR ou EN en datetime64 (valeurs illisibles -> NaT)."""

    def _replace_month(val):
        if pd.isna(val):
            return val
        text = str(val).strip()
        return MONTH_REGEX.sub(lambda m: FR_TO_EN_MONTHS[m.group(0).lower()], text)

    normalized = series.map(_replace_month)
    return pd.to_datetime(normalized, errors="coerce", format="mixed")


def pick_column(df: pd.DataFrame, candidates: list[str]) -> pd.Series:
    """Retourne la première colonne existante parmi plusieurs noms possibles (export FR / EN).

    Si aucune n'existe, retourne une série de NaN alignée sur l'index du DataFrame.
    """
    for col in candidates:
        if col in df.columns:
            return df[col]
    return pd.Series(np.nan, index=df.index)


def to_float(series: pd.Series) -> pd.Series:
    """Convertit une série potentiellement textuelle à virgule décimale ('12,45') en float."""
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce")
    cleaned = series.astype(str).str.replace(",", ".", regex=False).str.strip()
    return pd.to_numeric(cleaned, errors="coerce")


def normalize_sport(raw_type: str | float | None, activity_name: str | float | None = "") -> str:
    """Normalise le type d'activité Strava en 4 catégories : Trail, Running, Cycling, Other.

    Une course à pied dont le nom contient "trail" est classée Trail.
    """
    t = str(raw_type).strip().lower() if pd.notna(raw_type) else ""
    name = str(activity_name).strip().lower() if pd.notna(activity_name) else ""

    if t in TRAIL_TYPES:
        return "Trail"
    if t in RUN_TYPES:
        return "Trail" if "trail" in name else "Running"
    if t in CYCLING_TYPES:
        return "Cycling"
    return "Other"


def normalize_sport_detailed(raw_type: str | float | None, activity_name: str | float | None = "") -> str:
    """Normalise le type d'activité en 9 catégories détaillées (incluant sports indoor et sans distance)."""
    t = str(raw_type).strip().lower() if pd.notna(raw_type) else ""
    name = str(activity_name).strip().lower() if pd.notna(activity_name) else ""

    if t in TRAIL_TYPES:
        return "Trail"
    if t in RUN_TYPES:
        return "Trail" if "trail" in name else "Running"
    if t in DETAILED_CYCLING_TYPES:
        return "Cycling"
    if t in STRENGTH_TYPES or "muscu" in name:
        return "Strength"
    if t in SWIMMING_TYPES or any(k in name for k in ("natation", "piscine")):
        return "Swimming"
    if t in HIKING_TYPES:
        return "Hiking"
    if t in RACKET_TYPES or any(k in name for k in ("padel", "squash", "tennis")):
        return "Racket"
    if t in CARDIO_TYPES:
        return "Cardio"
    return "Other"


def compute_session_load(
    moving_time_min: pd.Series,
    avg_hr: pd.Series,
    km_effort: pd.Series,
    hr_rest: float = 50.0,
    hr_max: float = 190.0,
) -> pd.Series:
    """Calcule la charge TRIMP normalisée (Banister) avec repli sur km_effort ou durée si FC absente."""
    dur = pd.to_numeric(moving_time_min, errors="coerce").fillna(0.0)
    hr = pd.to_numeric(avg_hr, errors="coerce")
    km_eff = pd.to_numeric(km_effort, errors="coerce").fillna(0.0)

    hrr = ((hr - hr_rest) / max(hr_max - hr_rest, 40.0)).clip(lower=0.10, upper=1.05)
    trimp = dur * hrr * 0.64 * np.exp(1.92 * hrr) / 2.2
    fallback = pd.Series(np.where(km_eff > 0, km_eff * 3.5, dur * 0.35), index=dur.index).clip(lower=5.0, upper=400.0)
    return trimp.combine_first(fallback).round(1)
