"""Exécute le job Dagster complet (ingestion démo -> dbt build -> export) dans un dossier temporaire."""

import os
import subprocess
import sys
from pathlib import Path

import duckdb
import pytest

PROJECT_DIR = Path(__file__).resolve().parent.parent


@pytest.mark.integration
def test_job_complet_en_mode_demo(tmp_path):
    data_dir = tmp_path / "data"
    dagster_home = tmp_path / "dagster_home"
    dagster_home.mkdir()
    env = {
        **os.environ,
        "SOURCE_MODE": "demo",
        "DATA_DIR": str(data_dir),
        "DAGSTER_HOME": str(dagster_home),
        "PYTHONIOENCODING": "utf-8",
    }
    env.pop("DUCKDB_PATH", None)
    dagster = Path(sys.executable).with_name("dagster")
    result = subprocess.run(
        [str(dagster), "job", "execute", "-m", "endurance_pipeline.definitions", "-j", "endurance_pipeline"],
        cwd=PROJECT_DIR, env=env, capture_output=True, text=True, encoding="utf-8", timeout=600,
    )
    assert result.returncode == 0, result.stdout[-4000:] + result.stderr[-4000:]
    assert "RUN_SUCCESS" in result.stdout + result.stderr

    marts = sorted(p.name for p in (data_dir / "marts").glob("*.parquet"))
    assert marts == [
        "dim_date.parquet", "fct_activities.parquet", "fct_daily_training_load.parquet",
        "fct_wellness_daily.parquet", "mart_athlete_daily.parquet", "mart_weekly_summary.parquet",
    ]
    con = duckdb.connect()
    days = con.execute(f"SELECT count(*) FROM '{(data_dir / 'marts' / 'mart_athlete_daily.parquet').as_posix()}'").fetchone()[0]
    sessions = con.execute(f"SELECT count(*) FROM '{(data_dir / 'marts' / 'fct_activities.parquet').as_posix()}'").fetchone()[0]
    assert days == 699
    assert sessions == 411
