"""Configuration du pipeline, lue depuis l'environnement (Docker, CI) avec des valeurs locales par défaut."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
SOURCE_MODES = ("demo", "coros", "strava_csv")


@dataclass(frozen=True)
class Settings:
    source_mode: str
    data_dir: Path
    duckdb_path: Path
    dbt_project_dir: Path
    strava_csv_path: Path
    wellness_csv_path: Path
    coros_db_path: Path

    @property
    def landing_dir(self) -> Path:
        """Archive Parquet de chaque ingestion (rejouable, auditable)."""
        return self.data_dir / "landing"

    @property
    def inbox_dir(self) -> Path:
        """Dossier surveillé par le sensor : y déposer un nouvel export déclenche un run."""
        return self.data_dir / "inbox"

    @property
    def marts_dir(self) -> Path:
        """Export Parquet des marts, lu par le dashboard Evidence."""
        return self.data_dir / "marts"

    @property
    def demo_dir(self) -> Path:
        return self.data_dir / "demo_sources"


def _path(env: str, default: Path) -> Path:
    value = os.environ.get(env)
    return Path(value).expanduser().resolve() if value else default


def load_settings() -> Settings:
    data_dir = _path("DATA_DIR", PROJECT_DIR / "data")
    mode = os.environ.get("SOURCE_MODE", "demo").strip().lower()
    if mode not in SOURCE_MODES:
        raise ValueError(f"SOURCE_MODE invalide : {mode!r} (attendu : {', '.join(SOURCE_MODES)})")
    default_db = "warehouse_demo.duckdb" if mode == "demo" else "warehouse.duckdb"
    return Settings(
        source_mode=mode,
        data_dir=data_dir,
        duckdb_path=_path("DUCKDB_PATH", data_dir / default_db),
        dbt_project_dir=_path("DBT_PROJECT_DIR", PROJECT_DIR / "dbt"),
        strava_csv_path=_path("STRAVA_CSV_PATH", data_dir / "inbox" / "activities.csv"),
        wellness_csv_path=_path("WELLNESS_CSV_PATH", data_dir / "inbox" / "wellness.csv"),
        coros_db_path=_path("COROS_DB_PATH", Path.home() / ".config" / "coros-mcp" / "cache.db"),
    )
