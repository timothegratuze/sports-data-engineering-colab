import pandas as pd
import pytest

from sportsde.demo import (
    WELLNESS_HEADERS,
    generate_demo_2y_activities,
    generate_demo_platform_sources,
    generate_demo_sources,
)


@pytest.fixture(scope="module")
def platform_sources(tmp_path_factory):
    act, well = generate_demo_platform_sources(tmp_path_factory.mktemp("demo"))
    return pd.read_csv(act), pd.read_csv(well)


def test_generate_demo_sources_deterministe(tmp_path):
    (tmp_path / "x").mkdir()
    (tmp_path / "y").mkdir()
    a1, w1 = generate_demo_sources(tmp_path / "x", seed=7)
    a2, w2 = generate_demo_sources(tmp_path / "y", seed=7)
    assert a1.read_bytes() == a2.read_bytes()
    assert w1.read_bytes() == w2.read_bytes()


def test_activites_2_ans_contiennent_les_defauts_prevus(tmp_path):
    df = pd.read_csv(generate_demo_2y_activities(tmp_path / "a.csv"))
    assert df["Activity ID"].duplicated().sum() == 2
    assert (df["Distance"] == 0).sum() == 1


class TestWellnessPlateforme:
    def test_contrat_de_colonnes(self, platform_sources):
        _, well = platform_sources
        assert well.columns.tolist() == WELLNESS_HEADERS

    def test_couvre_la_periode_des_activites(self, platform_sources):
        act, well = platform_sources
        act_days = pd.to_datetime(act["Activity Date"]).dt.normalize()
        assert well["date"].min() == act_days.min().strftime("%Y-%m-%d")
        assert well["date"].max() == act_days.max().strftime("%Y-%m-%d")

    def test_defauts_de_qualite_volontaires(self, platform_sources):
        _, well = platform_sources
        assert well["date"].duplicated().sum() >= 2
        assert (well["hrv_ms"] < 0).sum() == 1
        assert (well["sleep_hours"] > 16).sum() == 1
        n_days = pd.to_datetime(well["date"]).nunique()
        span = (pd.to_datetime(well["date"]).max() - pd.to_datetime(well["date"]).min()).days + 1
        assert n_days < span  # nuits manquantes

    def test_hrv_plus_basse_apres_grosse_charge(self, platform_sources):
        act, well = platform_sources
        effort = (act["Distance"] + act["Elevation Gain"] / 100.0).groupby(
            pd.to_datetime(act["Activity Date"]).dt.normalize()
        ).sum()
        well = well[(well["hrv_ms"] > 0)].drop_duplicates("date").copy()
        well["prev_effort"] = (pd.to_datetime(well["date"]) - pd.Timedelta(days=1)).map(effort).fillna(0.0)
        heavy = well.loc[well["prev_effort"] >= 25, "hrv_ms"].mean()
        rest = well.loc[well["prev_effort"] == 0, "hrv_ms"].mean()
        assert heavy < rest - 5

    def test_deterministe(self, tmp_path):
        a1, w1 = generate_demo_platform_sources(tmp_path / "x", seed=3)
        a2, w2 = generate_demo_platform_sources(tmp_path / "y", seed=3)
        assert a1.read_bytes() == a2.read_bytes()
        assert w1.read_bytes() == w2.read_bytes()
