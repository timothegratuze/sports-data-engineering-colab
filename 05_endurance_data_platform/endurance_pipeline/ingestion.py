"""Ingestion : extraction des sources, contrat de colonnes `raw`, archivage Parquet et chargement DuckDB.

Le chargement est idempotent : chaque source est un instantané complet (export Strava, cache COROS,
générateur démo) qui remplace intégralement les tables `raw` par la source active (`SOURCE_MODE`).
L'archive Parquet dans `landing/` reste partitionnée par source et date d'ingestion.
Les transformations métier (dédoublonnage, bornes, mapping des sports) sont faites par dbt.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import duckdb
import pandas as pd
from sportsde.coros import read_coros_activities, read_coros_wellness
from sportsde.demo import generate_demo_platform_sources
from sportsde.strava import parse_strava_date, pick_column, to_float

from endurance_pipeline.config import Settings, load_settings

# Contrat des tables raw : nom de colonne -> type DuckDB
RAW_ACTIVITIES_SCHEMA: dict[str, str] = {
    "source_system": "VARCHAR",
    "activity_id": "VARCHAR",
    "activity_ts": "TIMESTAMP",
    "activity_name": "VARCHAR",
    "activity_type": "VARCHAR",
    "moving_time_s": "DOUBLE",
    "elapsed_time_s": "DOUBLE",
    "distance_km": "DOUBLE",
    "elevation_gain_m": "DOUBLE",
    "avg_hr": "DOUBLE",
    "_row_number": "BIGINT",
    "_source_file": "VARCHAR",
    "_ingested_at": "TIMESTAMP",
}
RAW_WELLNESS_SCHEMA: dict[str, str] = {
    "source_system": "VARCHAR",
    "date": "DATE",
    "sleep_hours": "DOUBLE",
    "deep_sleep_min": "DOUBLE",
    "hrv_ms": "DOUBLE",
    "resting_hr": "DOUBLE",
    "sleep_score": "DOUBLE",
    "_row_number": "BIGINT",
    "_source_file": "VARCHAR",
    "_ingested_at": "TIMESTAMP",
}
RAW_TABLES = {"activities": RAW_ACTIVITIES_SCHEMA, "wellness": RAW_WELLNESS_SCHEMA}


@dataclass(frozen=True)
class Extract:
    """Données brutes d'une source, encore au format de l'export d'origine."""

    source_system: str
    activities: pd.DataFrame
    activities_file: str
    wellness: pd.DataFrame | None
    wellness_file: str | None


def extract(settings: Settings) -> Extract:
    """Lit la source configurée par SOURCE_MODE."""
    if settings.source_mode == "demo":
        act_path, well_path = generate_demo_platform_sources(settings.demo_dir)
        return Extract("demo", pd.read_csv(act_path), act_path.name, pd.read_csv(well_path), well_path.name)

    if settings.source_mode == "coros":
        db = settings.coros_db_path
        return Extract("coros", read_coros_activities(db), db.name, read_coros_wellness(db), db.name)

    # strava_csv : export Strava (FR ou EN) + bien-être facultatif (Runalyze, Intervals.icu, export COROS)
    if not settings.strava_csv_path.exists():
        raise FileNotFoundError(f"Export Strava introuvable : {settings.strava_csv_path}")
    wellness = None
    if settings.wellness_csv_path.exists():
        wellness = pd.read_csv(settings.wellness_csv_path)
    return Extract(
        "strava",
        pd.read_csv(settings.strava_csv_path),
        settings.strava_csv_path.name,
        wellness,
        settings.wellness_csv_path.name if wellness is not None else None,
    )


def standardize_activities(df: pd.DataFrame, source_system: str, source_file: str, ingested_at: datetime) -> pd.DataFrame:
    """Projette un export d'activités (Strava FR/EN ou COROS aplati) sur le contrat raw.activities."""
    out = pd.DataFrame(index=df.index)
    out["source_system"] = source_system
    out["activity_id"] = pick_column(df, ["ID de l'activité", "Activity ID"]).map(
        lambda v: None if pd.isna(v) or str(v).strip() == "" else str(v).strip().removesuffix(".0")
    )
    out["activity_ts"] = parse_strava_date(pick_column(df, ["Date de l'activité", "Activity Date"]))
    out["activity_name"] = pick_column(df, ["Nom de l'activité", "Activity Name"]).astype("string").str.strip()
    out["activity_type"] = pick_column(df, ["Type d'activité", "Activity Type"]).astype("string").str.strip()
    out["moving_time_s"] = to_float(pick_column(df, ["Durée de déplacement", "Moving Time"]))
    out["elapsed_time_s"] = to_float(pick_column(df, ["Temps écoulé", "Elapsed Time"]))
    distance_km = to_float(pick_column(df, ["Distance"]))
    if "Distance.1" in df.columns:  # export Strava FR : la 2e colonne Distance est en mètres
        distance_km = (to_float(df["Distance.1"]) / 1000.0).combine_first(distance_km)
    out["distance_km"] = distance_km
    out["elevation_gain_m"] = to_float(pick_column(df, ["Dénivelé positif", "Elevation Gain"]))
    out["avg_hr"] = to_float(pick_column(df, ["Fréquence cardiaque moyenne", "Average Heart Rate"]))
    out["_row_number"] = range(1, len(df) + 1)
    out["_source_file"] = source_file
    out["_ingested_at"] = pd.Timestamp(ingested_at)
    return out.reset_index(drop=True)[list(RAW_ACTIVITIES_SCHEMA)]


def standardize_wellness(df: pd.DataFrame, source_system: str, source_file: str, ingested_at: datetime) -> pd.DataFrame:
    """Projette un export bien-être sur le contrat raw.wellness (les bornes sont appliquées par dbt)."""
    out = pd.DataFrame(index=df.index)
    out["source_system"] = source_system
    out["date"] = pd.to_datetime(pick_column(df, ["date", "Date", "calendarDate"]), errors="coerce").dt.date
    sleep_hours = to_float(pick_column(df, ["sleep_hours", "Sleep Hours"]))
    if sleep_hours.isna().all() and "sleepSecs" in df.columns:
        sleep_hours = to_float(df["sleepSecs"]) / 3600.0
    out["sleep_hours"] = sleep_hours
    out["deep_sleep_min"] = to_float(pick_column(df, ["deep_sleep_min", "Deep Sleep Min"]))
    out["hrv_ms"] = to_float(pick_column(df, ["hrv_ms", "hrv", "HRV"]))
    out["resting_hr"] = to_float(pick_column(df, ["resting_hr", "restingHR", "Resting HR"]))
    out["sleep_score"] = to_float(pick_column(df, ["sleep_score", "Sleep Score"]))
    out["_row_number"] = range(1, len(df) + 1)
    out["_source_file"] = source_file
    out["_ingested_at"] = pd.Timestamp(ingested_at)
    return out.reset_index(drop=True)[list(RAW_WELLNESS_SCHEMA)]


def land_parquet(df: pd.DataFrame, landing_dir: Path, entity: str, source_system: str, ingested_at: datetime) -> Path:
    """Archive l'instantané : landing/<entity>/source=<src>/ingested_at=<ts>/data.parquet."""
    stamp = ingested_at.strftime("%Y%m%dT%H%M%SZ")
    path = landing_dir / entity / f"source={source_system}" / f"ingested_at={stamp}" / "data.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path, index=False)
    return path


def ensure_raw_tables(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("CREATE SCHEMA IF NOT EXISTS raw")
    for table, schema in RAW_TABLES.items():
        cols = ", ".join(f'"{c}" {t}' for c, t in schema.items())
        con.execute(f"CREATE TABLE IF NOT EXISTS raw.{table} ({cols})")


def clear_raw(con: duckdb.DuckDBPyConnection, table: str) -> None:
    """Vide la table raw dans une transaction (ex. quand la source active n'a pas d'export bien-être)."""
    if table not in RAW_TABLES:
        raise ValueError(f"Table raw inconnue : {table}")
    ensure_raw_tables(con)
    con.begin()
    try:
        con.execute(f"DELETE FROM raw.{table}")
        con.commit()
    except Exception:
        con.rollback()
        raise


def load_raw(con: duckdb.DuckDBPyConnection, table: str, df: pd.DataFrame) -> int:
    """Remplace, dans une transaction, tout le contenu de `raw.{table}` par le nouvel instantané."""
    if list(df.columns) != list(RAW_TABLES[table]):
        raise ValueError(f"raw.{table} : colonnes hors contrat {list(df.columns)}")
    ensure_raw_tables(con)
    con.begin()
    try:
        con.execute(f"DELETE FROM raw.{table}")
        con.register("incoming", df)
        con.execute(f"INSERT INTO raw.{table} BY NAME SELECT * FROM incoming")
        con.unregister("incoming")
        con.commit()
    except Exception:
        con.rollback()
        raise
    return len(df)


def run_ingestion(settings: Settings | None = None) -> dict[str, int]:
    """Extraction + archivage + chargement raw (utilisé par la CLI ; Dagster appelle les étapes une à une)."""
    settings = settings or load_settings()
    ingested_at = datetime.now(UTC).replace(tzinfo=None, microsecond=0)
    ext = extract(settings)
    counts: dict[str, int] = {}
    settings.duckdb_path.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(settings.duckdb_path)) as con:
        act = standardize_activities(ext.activities, ext.source_system, ext.activities_file, ingested_at)
        land_parquet(act, settings.landing_dir, "activities", ext.source_system, ingested_at)
        counts["activities"] = load_raw(con, "activities", act)
        if ext.wellness is not None:
            well = standardize_wellness(ext.wellness, ext.source_system, ext.wellness_file or "", ingested_at)
            land_parquet(well, settings.landing_dir, "wellness", ext.source_system, ingested_at)
            counts["wellness"] = load_raw(con, "wellness", well)
        else:
            clear_raw(con, "wellness")
            counts["wellness"] = 0
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Charge la source configurée (SOURCE_MODE) dans les tables raw DuckDB.")
    parser.parse_args()
    settings = load_settings()
    counts = run_ingestion(settings)
    print(f"Ingestion {settings.source_mode} -> {settings.duckdb_path} : {counts}")


if __name__ == "__main__":
    main()
