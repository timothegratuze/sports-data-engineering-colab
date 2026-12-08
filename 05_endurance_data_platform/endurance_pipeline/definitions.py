"""Point d'entrée Dagster (`dagster dev -m endurance_pipeline.definitions`)."""

from __future__ import annotations

from dagster import Definitions
from dagster_dbt import DbtCliResource

from endurance_pipeline.assets import (
    endurance_dbt_models,
    marts_export,
    raw_activities_contract,
    raw_activities_not_empty,
    raw_sources,
    raw_wellness_contract,
)
from endurance_pipeline.automation import daily_schedule, endurance_job, inbox_sensor
from endurance_pipeline.resources import DBT_EXECUTABLE, SETTINGS, WarehouseResource, dbt_project

defs = Definitions(
    assets=[raw_sources, endurance_dbt_models, marts_export],
    asset_checks=[raw_activities_contract, raw_wellness_contract, raw_activities_not_empty],
    jobs=[endurance_job],
    schedules=[daily_schedule],
    sensors=[inbox_sensor],
    resources={
        "warehouse": WarehouseResource(path=str(SETTINGS.duckdb_path)),
        "dbt": DbtCliResource(project_dir=dbt_project, dbt_executable=DBT_EXECUTABLE),
    },
)
