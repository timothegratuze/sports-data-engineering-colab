"""Assets Dagster : ingestion raw (Python), transformations (dbt), export des marts (Parquet).

Pas de `from __future__ import annotations` ici : Dagster lit le type du paramètre `context` à l'exécution.
"""

from datetime import UTC, datetime

import duckdb
from dagster import (
    AssetCheckResult,
    AssetCheckSeverity,
    AssetExecutionContext,
    AssetKey,
    AssetSpec,
    MaterializeResult,
    MetadataValue,
    asset,
    asset_check,
    multi_asset,
)
from dagster_dbt import DbtCliResource, dbt_assets, get_asset_key_for_model

from endurance_pipeline.config import load_settings
from endurance_pipeline.ingestion import (
    RAW_TABLES,
    clear_raw,
    extract,
    land_parquet,
    load_raw,
    standardize_activities,
    standardize_wellness,
)
from endurance_pipeline.resources import EnduranceDbtTranslator, WarehouseResource, dbt_project

RAW_ACTIVITIES = AssetKey(["raw", "activities"])
RAW_WELLNESS = AssetKey(["raw", "wellness"])
DASHBOARD_STORAGE_VERSION = "v1.0.0"
EXPORTED_MARTS = [
    "dim_date",
    "fct_activities",
    "fct_wellness_daily",
    "fct_daily_training_load",
    "mart_athlete_daily",
    "mart_weekly_summary",
]


# --- 1. Ingestion -------------------------------------------------------------------------------

@multi_asset(
    specs=[
        AssetSpec(RAW_ACTIVITIES, group_name="raw", kinds={"python", "duckdb"},
                  description="Instantané des activités de la source configurée (SOURCE_MODE), au contrat raw."),
        AssetSpec(RAW_WELLNESS, group_name="raw", kinds={"python", "duckdb"},
                  description="Instantané des nuits (sommeil, HRV, FC de repos), au contrat raw."),
    ],
    can_subset=False,
)
def raw_sources(context: AssetExecutionContext, warehouse: WarehouseResource):
    """Extrait la source, archive l'instantané en Parquet (landing) et remplace les tables raw par cette source."""
    settings = load_settings()
    ingested_at = datetime.now(UTC).replace(tzinfo=None, microsecond=0)
    ext = extract(settings)
    context.log.info(f"Source {ext.source_system} : {len(ext.activities)} activités lues")

    act = standardize_activities(ext.activities, ext.source_system, ext.activities_file, ingested_at)
    act_landing = land_parquet(act, settings.landing_dir, "activities", ext.source_system, ingested_at)
    with warehouse.connect() as con:
        n_act = load_raw(con, "activities", act)
        n_well = 0
        well_landing = None
        if ext.wellness is not None:
            well = standardize_wellness(ext.wellness, ext.source_system, ext.wellness_file or "", ingested_at)
            well_landing = land_parquet(well, settings.landing_dir, "wellness", ext.source_system, ingested_at)
            n_well = load_raw(con, "wellness", well)
        else:
            clear_raw(con, "wellness")

    yield MaterializeResult(
        asset_key=RAW_ACTIVITIES,
        metadata={
            "source_system": ext.source_system,
            "rows": n_act,
            "landing_file": MetadataValue.path(str(act_landing)),
            "ingested_at": ingested_at.isoformat(),
        },
    )
    yield MaterializeResult(
        asset_key=RAW_WELLNESS,
        metadata={
            "source_system": ext.source_system,
            "rows": n_well,
            "landing_file": MetadataValue.path(str(well_landing)) if well_landing else "aucun export bien-être",
            "ingested_at": ingested_at.isoformat(),
        },
    )


def _raw_contract_check(warehouse: WarehouseResource, table: str) -> AssetCheckResult:
    expected = list(RAW_TABLES[table])
    with warehouse.connect(read_only=True) as con:
        actual = [r[0] for r in con.execute(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema = 'raw' AND table_name = ? ORDER BY ordinal_position",
            [table],
        ).fetchall()]
        rows = con.execute(f"SELECT count(*) FROM raw.{table}").fetchone()[0] if actual else 0
    return AssetCheckResult(
        passed=actual == expected,
        severity=AssetCheckSeverity.ERROR,
        metadata={"expected_columns": expected, "actual_columns": actual, "rows": rows},
    )


@asset_check(asset=RAW_ACTIVITIES, description="Colonnes de raw.activities conformes au contrat d'ingestion.", blocking=True)
def raw_activities_contract(warehouse: WarehouseResource) -> AssetCheckResult:
    return _raw_contract_check(warehouse, "activities")


@asset_check(asset=RAW_WELLNESS, description="Colonnes de raw.wellness conformes au contrat d'ingestion.", blocking=True)
def raw_wellness_contract(warehouse: WarehouseResource) -> AssetCheckResult:
    return _raw_contract_check(warehouse, "wellness")


@asset_check(asset=RAW_ACTIVITIES, description="Au moins une activité chargée (un export vide signale une extraction cassée).", blocking=True)
def raw_activities_not_empty(warehouse: WarehouseResource) -> AssetCheckResult:
    with warehouse.connect(read_only=True) as con:
        rows = con.execute("SELECT count(*) FROM raw.activities").fetchone()[0]
    return AssetCheckResult(passed=rows > 0, metadata={"rows": rows})


# --- 2. Transformations dbt ---------------------------------------------------------------------

@dbt_assets(manifest=dbt_project.manifest_path, project=dbt_project, dagster_dbt_translator=EnduranceDbtTranslator())
def endurance_dbt_models(context: AssetExecutionContext, dbt: DbtCliResource):
    """`dbt build` : seeds, modèles et tests (remontés en asset checks Dagster)."""
    yield from dbt.cli(["build"], context=context).stream()


# --- 3. Export pour le dashboard ----------------------------------------------------------------

@asset(
    group_name="exports",
    kinds={"duckdb", "parquet"},
    deps=[get_asset_key_for_model([endurance_dbt_models], name) for name in EXPORTED_MARTS],
    description=(
        "Marts exportés hors du warehouse : un Parquet par mart (échange, archivage) et une petite base "
        "DuckDB endurance.duckdb lue par le dashboard Evidence, sans jamais verrouiller le warehouse."
    ),
)
def marts_export(context: AssetExecutionContext, warehouse: WarehouseResource) -> MaterializeResult:
    out_dir = load_settings().marts_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    with warehouse.connect(read_only=True) as con:
        for name in EXPORTED_MARTS:
            target = (out_dir / f"{name}.parquet").as_posix()
            con.execute(f"COPY (SELECT * FROM marts.{name}) TO '{target}' (FORMAT PARQUET)")
            counts[name] = con.execute(f"SELECT count(*) FROM marts.{name}").fetchone()[0]

    # Base du dashboard reconstruite depuis les Parquet, puis remplacée d'un bloc (pas de lecture à moitié écrite)
    dashboard_db = out_dir / "endurance.duckdb"
    tmp_db = out_dir / "endurance.duckdb.tmp"
    tmp_db.unlink(missing_ok=True)
    with duckdb.connect() as out:
        # Format de stockage DuckDB 1.x : le connecteur DuckDB d'Evidence embarque un moteur plus ancien
        # que la librairie Python et ne lit pas les fichiers au format de stockage le plus récent.
        out.execute(f"ATTACH '{tmp_db.as_posix()}' AS dashboard (STORAGE_VERSION '{DASHBOARD_STORAGE_VERSION}')")
        for name in EXPORTED_MARTS:
            out.execute(
                f"CREATE TABLE dashboard.{name} AS "
                f"SELECT * FROM read_parquet('{(out_dir / f'{name}.parquet').as_posix()}')"
            )
        out.execute("DETACH dashboard")
    tmp_db.replace(dashboard_db)

    context.log.info(f"Marts exportés vers {out_dir} : {counts}")
    return MaterializeResult(metadata={
        "output_dir": MetadataValue.path(str(out_dir)),
        "dashboard_db": MetadataValue.path(str(dashboard_db)),
        **{f"rows_{k}": v for k, v in counts.items()},
    })
