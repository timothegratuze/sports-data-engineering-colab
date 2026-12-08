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
