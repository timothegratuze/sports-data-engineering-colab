import json
import sqlite3

import pytest

from sportsde.coros import (
    ACTIVITY_COLUMNS,
    WELLNESS_COLUMNS,
    map_sport_type,
    parse_activity_datetime,
    parse_coros_date_key,
    read_coros_activities,
    read_coros_wellness,
)


@pytest.fixture
def coros_db(tmp_path):
    """Cache coros-mcp minimal : 2 activités, 2 jours de mesures, 1 nuit."""
    db = tmp_path / "cache.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE activities (activity_id TEXT, start_day TEXT, data TEXT)")
    con.execute("CREATE TABLE daily_records (date TEXT, data TEXT)")
    con.execute("CREATE TABLE sleep_records (date TEXT, data TEXT)")
    con.executemany(
        "INSERT INTO activities VALUES (?, ?, ?)",
        [
            ("a1", "20260301", json.dumps({
                "activity_id": "a1", "start_time": "20260301073000", "name": "Footing",
                "sport_type": 100, "distance_meters": 10250, "duration_seconds": 3300,
                "elevation_gain": 85, "avg_hr": 148, "training_load": 82,
            })),
            ("a2", "20260302", json.dumps({
                "sport_type": 9999, "sport_name": "Gravel bike", "distance_meters": None,
                "duration_seconds": None, "elevation_gain": None, "avg_hr": 0,
            })),
        ],
    )
    con.executemany(
        "INSERT INTO daily_records VALUES (?, ?)",
        [
            ("20260301", json.dumps({"avg_sleep_hrv": 64, "rhr": 47})),
            ("20260302", json.dumps({"avg_sleep_hrv": 0, "test_rhr": 49, "rhr": 51})),
        ],
    )
    con.execute(
        "INSERT INTO sleep_records VALUES (?, ?)",
        (
            "20260301",
            json.dumps({
                "total_duration_minutes": 450,
                "phases": {"deep_minutes": 92, "rem_minutes": 105, "light_minutes": 230, "awake_minutes": 23},
                "avg_hr": 48,
                "quality_score": 81,
            }),
        ),
    )
    con.commit()
    con.close()
    return db


class TestHelpers:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [("20260301", "2026-03-01"), ("2026-03-01T08:00", "2026-03-01"), ("", None), (None, None), ("abc", None)],
    )
    def test_parse_coros_date_key(self, raw, expected):
        assert parse_coros_date_key(raw) == expected

    def test_datetime_compacte(self):
        assert parse_activity_datetime("20260301073000", None) == "2026-03-01 07:30:00"

    def test_datetime_repli_sur_le_jour(self):
        assert parse_activity_datetime(None, "20260301") == "2026-03-01 08:00:00"
        assert parse_activity_datetime(None, None) == ""

    @pytest.mark.parametrize(
        ("code", "name", "expected"),
        [
            (102, None, "Trail Run"),
            (200, None, "Ride"),
            (202, None, "E-Bike Ride"),
            (300, None, "Swim"),
            (400, None, "Strength"),
            (1006, None, "Padel"),
            (9904, None, "Squash"),
            (None, "Trail running", "Trail Run"),
            (None, "Gravel bike", "Ride"),
            (None, "Yoga", "Yoga"),
            (777, None, "Sport 777"),
            (None, None, "Other"),
        ],
    )
    def test_map_sport_type(self, code, name, expected):
        assert map_sport_type(code, name) == expected


class TestReadCorosActivities:
    def test_contrat_de_colonnes(self, coros_db):
        assert read_coros_activities(coros_db).columns.tolist() == ACTIVITY_COLUMNS

    def test_valeurs_aplaties(self, coros_db):
        first = read_coros_activities(coros_db).iloc[0]
        assert first["Activity ID"] == "a1"
        assert first["Activity Date"] == "2026-03-01 07:30:00"
        assert first["Activity Type"] == "Run"
        assert first["Distance"] == 10.25
        assert first["Average Heart Rate"] == 148
        assert first["Training Load"] == 82

    def test_valeurs_manquantes(self, coros_db):
        second = read_coros_activities(coros_db).iloc[1]
        assert second["Activity ID"] == "a2"  # repli sur la colonne SQL
        assert second["Activity Name"] == "Ride"
        assert second["Distance"] == 0.0
        assert second["Moving Time"] == ""
        assert second["Average Heart Rate"] == ""  # FC à 0 = non mesurée
        assert second["Training Load"] == ""

    def test_base_absente(self, tmp_path):
        with pytest.raises(FileNotFoundError, match="coros-mcp"):
            read_coros_activities(tmp_path / "absente.db")


class TestReadCorosWellness:
    def test_fusion_par_date(self, coros_db):
        df = read_coros_wellness(coros_db)
        assert df.columns.tolist() == WELLNESS_COLUMNS
        assert df["date"].tolist() == ["2026-03-01", "2026-03-02"]

    def test_valeurs_sommeil_et_hrv(self, coros_db):
        day1 = read_coros_wellness(coros_db).iloc[0]
        assert day1["sleep_hours"] == 7.5
        assert day1["deep_sleep_min"] == 92
        assert day1["hrv_ms"] == 64
        assert day1["resting_hr"] == 47
        assert day1["sleep_score"] == 81
        assert day1["rem_sleep_min"] == 105
        assert day1["light_sleep_min"] == 230
        assert day1["awake_min"] == 23
        assert day1["sleep_avg_hr"] == 48

    def test_test_rhr_prioritaire_et_hrv_nulle_ignoree(self, coros_db):
        day2 = read_coros_wellness(coros_db).iloc[1]
        assert day2["resting_hr"] == 49
        assert day2["hrv_ms"] == ""
        assert day2["sleep_hours"] == ""
        assert day2["rem_sleep_min"] == ""
        assert day2["sleep_avg_hr"] == ""

    def test_lecture_seule(self, coros_db):
        before = coros_db.read_bytes()
        read_coros_activities(coros_db)
        read_coros_wellness(coros_db)
        assert coros_db.read_bytes() == before
