"""Ressources Dagster : warehouse DuckDB et projet dbt."""

from __future__ import annotations

import os
import shutil
import sys
from collections.abc import Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import duckdb
from dagster import AssetKey, ConfigurableResource
from dagster_dbt import DagsterDbtTranslator, DagsterDbtTranslatorSettings, DbtProject

from endurance_pipeline.config import load_settings

SETTINGS = load_settings()
# Le profil dbt lit DUCKDB_PATH : dbt et Dagster écrivent ainsi dans le même warehouse,
# y compris quand seul DATA_DIR est surchargé.
os.environ.setdefault("DUCKDB_PATH", str(SETTINGS.duckdb_path))

# dbt installé dans le même environnement que Dagster (venv, image Docker), même hors PATH
DBT_EXECUTABLE = shutil.which("dbt") or str(
    Path(sys.executable).with_name("dbt.exe" if os.name == "nt" else "dbt")
)

dbt_project = DbtProject(
    project_dir=SETTINGS.dbt_project_dir,
    profiles_dir=SETTINGS.dbt_project_dir,
    dbt_executable=DBT_EXECUTABLE,
)
# En développement (`dagster dev`), le manifest est régénéré au chargement ; en image Docker et en CI,
# il est produit en amont par `dbt parse`.
dbt_project.prepare_if_dev()


class WarehouseResource(ConfigurableResource):
    """Accès au fichier DuckDB. Un seul écrivain à la fois : les runs sont sérialisés (dagster.yaml)."""

    path: str

    @contextmanager
    def connect(self, read_only: bool = False):
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        con = duckdb.connect(self.path, read_only=read_only)
        try:
            yield con
        finally:
            con.close()


class EnduranceDbtTranslator(DagsterDbtTranslator):
    """Clés d'assets <couche>/<modèle> et groupes par couche dbt (staging, intermediate, marts)."""

    def __init__(self) -> None:
        super().__init__(settings=DagsterDbtTranslatorSettings(enable_asset_checks=True))

    def get_asset_key(self, dbt_resource_props: Mapping[str, Any]) -> AssetKey:
        if dbt_resource_props["resource_type"] == "source":
            # Les sources dbt raw.activities / raw.wellness sont les assets Python d'ingestion
            return AssetKey(["raw", dbt_resource_props["name"]])
        return AssetKey([_layer(dbt_resource_props), dbt_resource_props["name"]])

    def get_group_name(self, dbt_resource_props: Mapping[str, Any]) -> str | None:
        return _layer(dbt_resource_props)


def _layer(props: Mapping[str, Any]) -> str:
    if props["resource_type"] == "seed":
        return "reference"
    fqn = props.get("fqn", [])
    return fqn[1] if len(fqn) > 2 else "dbt"
