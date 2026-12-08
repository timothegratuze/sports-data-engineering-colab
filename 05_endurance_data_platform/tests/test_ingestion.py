from datetime import datetime

import duckdb
import pandas as pd
import pytest

from endurance_pipeline.config import load_settings
from endurance_pipeline.ingestion import (
    RAW_ACTIVITIES_SCHEMA,
    RAW_WELLNESS_SCHEMA,
    extract,
    land_parquet,
    load_raw,
    run_ingestion,
    standardize_activities,
    standardize_wellness,
)

INGESTED_AT = datetime(2026, 12, 1, 6, 0, 0)


@pytest.fixture
def settings(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("SOURCE_MODE", "demo")
    monkeypatch.delenv("DUCKDB_PATH", raising=False)
    return load_settings()


class TestStandardizeActivities:
    def test_export_strava_fr_avec_distance_en_metres(self):
        raw = pd.DataFrame({
            "ID de l'activité": [101.0, 102.0],
            "Date de l'activité": ["12 janv. 2026, 07:30:00", "3 févr. 2026, 18:05:10"],
            "Nom de l'activité": ["  Footing ", "Vélo"],
            "Type d'activité": ["Course à pied", "Vélo"],
            "Temps écoulé": [3700, 7300],
            "Distance": ["10,25", "40,00"],
            "Durée de déplacement": [3600, 7200],
            "Distance.1": [10250.0, None],
            "Dénivelé positif": [85, 400],
            "Fréquence cardiaque moyenne": [148, None],
        })
        out = standardize_activities(raw, "strava", "activities.csv", INGESTED_AT)
        assert list(out.columns) == list(RAW_ACTIVITIES_SCHEMA)
        assert out["activity_id"].tolist() == ["101", "102"]
        assert out["activity_ts"].iloc[0] == pd.Timestamp("2026-01-12 07:30:00")
        assert out["activity_name"].iloc[0] == "Footing"
        assert out["distance_km"].tolist() == [10.25, 40.0]  # mètres prioritaires, repli sur la colonne km
        assert out["_row_number"].tolist() == [1, 2]

    def test_export_coros_aplati(self, tmp_path):
        raw = pd.DataFrame({
            "Activity ID": ["c1"], "Activity Date": ["2026-03-01 07:30:00"], "Activity Name": ["Footing"],
            "Activity Type": ["Run"], "Moving Time": [""], "Elapsed Time": [3300], "Distance": [10.25],
            "Elevation Gain": [85], "Average Heart Rate": [""],
        })
        out = standardize_activities(raw, "coros", "cache.db", INGESTED_AT)
        assert out["moving_time_s"].isna().all()
        assert out["elapsed_time_s"].iloc[0] == 3300
        assert out["avg_hr"].isna().all()


def test_standardize_wellness_contrat():
    raw = pd.DataFrame({"date": ["2026-03-01", "pas une date"], "sleep_hours": ["7,5", "8"], "hrv_ms": [64, -5]})
    out = standardize_wellness(raw, "demo", "wellness.csv", INGESTED_AT)
    assert list(out.columns) == list(RAW_WELLNESS_SCHEMA)
    assert out["sleep_hours"].tolist() == [7.5, 8.0]
    assert pd.isna(out["date"].iloc[1])
    assert out["hrv_ms"].iloc[1] == -5  # les bornes sont appliquées par dbt, pas à l'ingestion


class TestLoadRaw:
    def _activities(self, source, ids):
        raw = pd.DataFrame({"Activity ID": ids, "Activity Date": ["2026-03-01 07:00:00"] * len(ids)})
        return standardize_activities(raw, source, "f.csv", INGESTED_AT)

    def test_rechargement_idempotent_et_isole_par_source(self):
        con = duckdb.connect()
        load_raw(con, "activities", self._activities("strava", ["1", "2"]), "strava")
        load_raw(con, "activities", self._activities("coros", ["9"]), "coros")
        load_raw(con, "activities", self._activities("strava", ["1", "2", "3"]), "strava")
        counts = dict(con.execute(
            "SELECT source_system, count(*) FROM raw.activities GROUP BY 1"
        ).fetchall())
        assert counts == {"strava": 3, "coros": 1}

    def test_refuse_un_dataframe_hors_contrat(self):
        con = duckdb.connect()
        with pytest.raises(ValueError, match="hors contrat"):
            load_raw(con, "activities", pd.DataFrame({"x": [1]}), "demo")


def test_land_parquet_partitionne_par_source_et_date(tmp_path):
    df = pd.DataFrame({"a": [1]})
    path = land_parquet(df, tmp_path, "activities", "demo", INGESTED_AT)
    assert path.relative_to(tmp_path).as_posix() == "activities/source=demo/ingested_at=20261201T060000Z/data.parquet"
    assert pd.read_parquet(path)["a"].tolist() == [1]


def test_extract_strava_csv_sans_export_leve_une_erreur(settings, monkeypatch):
    monkeypatch.setenv("SOURCE_MODE", "strava_csv")
    with pytest.raises(FileNotFoundError, match="Strava"):
        extract(load_settings())


def test_run_ingestion_demo_charge_les_deux_tables(settings):
    counts = run_ingestion(settings)
    assert counts["activities"] > 300
    assert counts["wellness"] > 600
    with duckdb.connect(str(settings.duckdb_path), read_only=True) as con:
        assert con.execute("SELECT count(*) FROM raw.activities").fetchone()[0] == counts["activities"]
    assert list((settings.landing_dir / "activities" / "source=demo").glob("*/data.parquet"))


def test_source_mode_invalide(monkeypatch):
    monkeypatch.setenv("SOURCE_MODE", "garmin")
    with pytest.raises(ValueError, match="SOURCE_MODE"):
        load_settings()
