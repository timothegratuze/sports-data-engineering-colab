import numpy as np
import pandas as pd
import pytest

from sportsde.strava import (
    FR_TO_EN_MONTHS,
    compute_session_load,
    normalize_sport,
    normalize_sport_detailed,
    parse_strava_date,
    pick_column,
    to_float,
)


class TestParseStravaDate:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("12 janv. 2026, 07:30:00", "2026-01-12 07:30:00"),
            ("3 févr. 2026, 18:05:10", "2026-02-03 18:05:10"),
            ("15 août 2025, 06:00:00", "2025-08-15 06:00:00"),
            ("1 déc. 2025, 12:00:00", "2025-12-01 12:00:00"),
            ("5 juillet 2026, 09:15:00", "2026-07-05 09:15:00"),
            ("Mar 4, 2026, 7:30:00 AM", "2026-03-04 07:30:00"),
        ],
    )
    def test_formats_fr_et_en(self, raw, expected):
        result = parse_strava_date(pd.Series([raw]))
        assert result.iloc[0] == pd.Timestamp(expected)

    def test_insensible_a_la_casse(self):
        result = parse_strava_date(pd.Series(["12 JANV. 2026, 07:30:00"]))
        assert result.iloc[0] == pd.Timestamp("2026-01-12 07:30:00")

    def test_mois_long_prioritaire_sur_abreviation(self):
        # "janvier" ne doit pas être remplacé partiellement par "janv" -> "Janier"
        result = parse_strava_date(pd.Series(["2 janvier 2026, 10:00:00"]))
        assert result.iloc[0] == pd.Timestamp("2026-01-02 10:00:00")

    def test_valeurs_manquantes_et_illisibles_donnent_nat(self):
        result = parse_strava_date(pd.Series([None, np.nan, "pas une date"]))
        assert result.isna().all()

    def test_dtype_datetime(self):
        result = parse_strava_date(pd.Series(["12 janv. 2026, 07:30:00"]))
        assert pd.api.types.is_datetime64_any_dtype(result)

    def test_tous_les_mois_fr_sont_mappes_vers_un_mois_en(self):
        en_months = {"Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"}
        assert set(FR_TO_EN_MONTHS.values()) == en_months


class TestPickColumn:
    def test_retourne_le_premier_candidat_present(self):
        df = pd.DataFrame({"Activity Date": [1], "Date de l'activité": [2]})
        result = pick_column(df, ["Date de l'activité", "Activity Date"])
        assert result.name == "Date de l'activité"

    def test_bascule_sur_le_nom_anglais(self):
        df = pd.DataFrame({"Activity Date": [1, 2]})
        assert pick_column(df, ["Date de l'activité", "Activity Date"]).tolist() == [1, 2]

    def test_aucun_candidat_donne_des_nan_alignes(self):
        df = pd.DataFrame({"x": [1, 2, 3]}, index=[10, 20, 30])
        result = pick_column(df, ["absente"])
        assert result.isna().all()
        assert result.index.tolist() == [10, 20, 30]


class TestToFloat:
    def test_virgule_decimale(self):
        assert to_float(pd.Series(["12,45", " 3,5 "])).tolist() == [12.45, 3.5]

    def test_valeurs_non_numeriques_donnent_nan(self):
        result = to_float(pd.Series(["abc", "", None]))
        assert result.isna().all()

    def test_serie_deja_numerique_inchangee(self):
        assert to_float(pd.Series([1, 2.5])).tolist() == [1.0, 2.5]


class TestNormalizeSport:
    @pytest.mark.parametrize(
        ("raw_type", "name", "expected"),
        [
            ("Course à pied", "Footing du matin", "Running"),
            ("Run", "", "Running"),
            ("Course à pied", "Sortie Trail des crêtes", "Trail"),
            ("Trail Run", "", "Trail"),
            ("course sur sentier", "", "Trail"),
            ("Vélo", "", "Cycling"),
            ("Virtual Ride", "", "Cycling"),
            ("VTT", "", "Cycling"),
            ("Natation", "", "Other"),
            ("  RUN  ", "", "Running"),
        ],
    )
    def test_categories(self, raw_type, name, expected):
        assert normalize_sport(raw_type, name) == expected

    def test_valeurs_manquantes(self):
        assert normalize_sport(np.nan, np.nan) == "Other"
        assert normalize_sport("Run", np.nan) == "Running"


class TestNormalizeSportDetailed:
    @pytest.mark.parametrize(
        ("raw_type", "name", "expected"),
        [
            ("Course à pied", "Footing du matin", "Running"),
            ("Course à pied", "Sortie Trail des crêtes", "Trail"),
            ("Trail Run", "", "Trail"),
            ("Vélo", "", "Cycling"),
            ("Sport 202", "Vélo électrique", "Cycling"),
            ("Strength", "Musculation", "Strength"),
            ("Musculation", "", "Strength"),
            ("Workout", "Muscu soir", "Strength"),
            ("Swim", "", "Swimming"),
            ("Sport 300", "Piscine", "Swimming"),
            ("Hike", "Randonnée", "Hiking"),
            ("Sport 1006", "Barcelone Padel", "Racket"),
            ("Sport 9904", "squash", "Racket"),
            ("Cardio", "Cardio Int.", "Cardio"),
            ("Yoga", "Mobilité", "Other"),
        ],
    )
    def test_categories_detaillees(self, raw_type, name, expected):
        assert normalize_sport_detailed(raw_type, name) == expected

    def test_valeurs_manquantes(self):
        assert normalize_sport_detailed(np.nan, np.nan) == "Other"
        assert normalize_sport_detailed("Run", np.nan) == "Running"


class TestComputeSessionLoad:
    def test_trimp_avec_fc_et_musculation_sans_distance(self):
        loads = compute_session_load(
            moving_time_min=pd.Series([60.0, 60.0, 55.0]),
            avg_hr=pd.Series([140.0, 165.0, 105.0]),
            km_effort=pd.Series([12.0, 12.0, 0.0]),
            hr_rest=50.0,
            hr_max=190.0,
        )
        assert loads.iloc[1] > loads.iloc[0]  # intensité plus élevée -> TRIMP plus élevé
        assert loads.iloc[2] > 0  # musculation à 0 km garde une charge cardio > 0

    def test_repli_sans_fc(self):
        loads = compute_session_load(
            moving_time_min=pd.Series([50.0, 60.0, 10.0]),
            avg_hr=pd.Series([np.nan, np.nan, np.nan]),
            km_effort=pd.Series([12.0, 0.0, 0.0]),
        )
        assert loads.iloc[0] == 42.0  # 12 * 3.5
        assert loads.iloc[1] == 21.0  # 60 * 0.35 (repli durée quand km_effort == 0)
        assert loads.iloc[2] == 5.0   # borné à 5.0 minimum
