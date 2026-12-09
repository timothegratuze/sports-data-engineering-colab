import os

import pytest
from dagster import AssetKey, DagsterInstance, Definitions, SkipReason, build_sensor_context

from endurance_pipeline.automation import inbox_sensor
from endurance_pipeline.definitions import defs


def test_definitions_chargeables():
    Definitions.validate_loadable(defs)


def test_graphe_d_assets_complet():
    graph = defs.resolve_asset_graph()
    keys = {k.to_user_string() for k in graph.get_all_asset_keys()}
    assert {"raw/activities", "raw/wellness", "staging/stg_activities", "marts/fct_daily_training_load",
            "marts/mart_athlete_daily", "marts_export"} <= keys
    # Les sources dbt sont branchées sur les assets d'ingestion Python (pas de source orpheline)
    stg = graph.get(AssetKey(["staging", "stg_activities"]))
    assert AssetKey(["raw", "activities"]) in stg.parent_keys


def test_tests_dbt_remontes_en_asset_checks():
    checks = {c.name for c in defs.resolve_asset_graph().asset_check_keys}
    assert "raw_activities_contract" in checks
    assert any(name.startswith("unique_") for name in checks)
    assert "assert_mart_daily_has_no_fanout" in checks
    assert "assert_tsb_is_previous_day_balance" in checks
    assert "assert_single_source_active" in checks


class TestInboxSensor:
    def _context(self, cursor=None):
        return build_sensor_context(instance=DagsterInstance.ephemeral(), cursor=cursor)

    def test_ignore_hors_mode_strava_csv(self, monkeypatch):
        monkeypatch.setenv("SOURCE_MODE", "demo")
        assert isinstance(inbox_sensor(self._context()), SkipReason)

    def test_declenche_un_run_puis_attend_un_nouvel_export(self, tmp_path, monkeypatch):
        monkeypatch.setenv("SOURCE_MODE", "strava_csv")
        monkeypatch.setenv("DATA_DIR", str(tmp_path))
        inbox = tmp_path / "inbox"
        inbox.mkdir()
        assert isinstance(inbox_sensor(self._context()), SkipReason)  # inbox vide

        (inbox / "activities.csv").write_text("Activity ID\n1\n")
        ctx = self._context()
        first = inbox_sensor(ctx)
        assert first.run_key
        assert isinstance(inbox_sensor(self._context(cursor=ctx.cursor)), SkipReason)  # rien de nouveau

        stat = (inbox / "activities.csv").stat()
        os.utime(inbox / "activities.csv", ns=(stat.st_atime_ns, stat.st_mtime_ns + 10**9))
        second = inbox_sensor(self._context(cursor=ctx.cursor))
        assert second.run_key != first.run_key


@pytest.mark.parametrize("name", ["daily_refresh"])
def test_schedule_quotidien(name):
    schedule = defs.resolve_schedule_def(name)
    assert schedule.cron_schedule == "0 6 * * *"
    assert schedule.execution_timezone == "Europe/Paris"
