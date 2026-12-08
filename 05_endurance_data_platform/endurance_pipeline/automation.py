"""Job, planification quotidienne et sensor sur le dossier d'entrée."""

import json

from dagster import (
    AssetSelection,
    DefaultScheduleStatus,
    DefaultSensorStatus,
    RunRequest,
    ScheduleDefinition,
    SensorEvaluationContext,
    SkipReason,
    define_asset_job,
    sensor,
)

from endurance_pipeline.config import load_settings

endurance_job = define_asset_job(
    name="endurance_pipeline",
    selection=AssetSelection.all(),
    description="Ingestion de la source configurée, dbt build (modèles + tests), export des marts.",
)

daily_schedule = ScheduleDefinition(
    name="daily_refresh",
    job=endurance_job,
    cron_schedule="0 6 * * *",
    execution_timezone="Europe/Paris",
    default_status=DefaultScheduleStatus.STOPPED,
    description="Rafraîchissement quotidien à 6 h (synchro montre de la nuit).",
)

WATCHED_FILES = ("activities.csv", "wellness.csv")


@sensor(
    job=endurance_job,
    minimum_interval_seconds=60,
    default_status=DefaultSensorStatus.STOPPED,
    description="Déclenche un run quand un export (activities.csv, wellness.csv) est déposé ou modifié dans data/inbox/.",
)
def inbox_sensor(context: SensorEvaluationContext):
    settings = load_settings()
    if settings.source_mode != "strava_csv":
        return SkipReason(f"SOURCE_MODE={settings.source_mode} : le dossier inbox n'est lu qu'en mode strava_csv")

    state = {
        name: (settings.inbox_dir / name).stat().st_mtime_ns
        for name in WATCHED_FILES
        if (settings.inbox_dir / name).exists()
    }
    if not state:
        return SkipReason(f"Aucun export dans {settings.inbox_dir}")

    cursor = json.dumps(state, sort_keys=True)
    if cursor == context.cursor:
        return SkipReason("Aucun nouvel export depuis le dernier run")
    context.update_cursor(cursor)
    return RunRequest(run_key=cursor, tags={"trigger": "inbox", "files": ",".join(sorted(state))})
