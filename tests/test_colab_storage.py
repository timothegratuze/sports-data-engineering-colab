import sys
import time
import types

import pytest

from sportsde.colab import ensure_local_file
from sportsde.storage import benchmark_read


class TestEnsureLocalFile:
    def test_fichier_present_retourne_tel_quel(self, tmp_path):
        f = tmp_path / "activities.csv"
        f.write_text("a,b\n1,2\n")
        assert ensure_local_file(f, "activities.csv") == f

    def test_fichier_absent_hors_colab_leve_une_erreur(self, tmp_path, monkeypatch):
        monkeypatch.setitem(sys.modules, "google.colab", None)
        with pytest.raises(FileNotFoundError, match="activities.csv"):
            ensure_local_file(tmp_path / "absent.csv", "activities.csv")

    def test_fichier_absent_sur_colab_utilise_le_fichier_importe(self, tmp_path, monkeypatch):
        files = types.SimpleNamespace(upload=lambda: {"mon_export.csv": b"a,b\n"})
        monkeypatch.setitem(sys.modules, "google", types.ModuleType("google"))
        monkeypatch.setitem(sys.modules, "google.colab", types.SimpleNamespace(files=files))
        result = ensure_local_file(tmp_path / "absent.csv", "activities.csv")
        assert result.name == "mon_export.csv"

    def test_import_annule_sur_colab_leve_une_erreur(self, tmp_path, monkeypatch):
        files = types.SimpleNamespace(upload=lambda: {})
        monkeypatch.setitem(sys.modules, "google", types.ModuleType("google"))
        monkeypatch.setitem(sys.modules, "google.colab", types.SimpleNamespace(files=files))
        with pytest.raises(FileNotFoundError, match="Aucun fichier"):
            ensure_local_file(tmp_path / "absent.csv", "activities.csv")


class TestBenchmarkRead:
    def test_appelle_la_fonction_warmup_plus_repeats_fois(self):
        calls = []
        benchmark_read(lambda: calls.append(1), repeats=4, warmup=2)
        assert len(calls) == 6

    def test_sans_warmup(self):
        calls = []
        benchmark_read(lambda: calls.append(1), repeats=3, warmup=0)
        assert len(calls) == 3

    def test_le_warmup_n_est_pas_chronometre(self):
        calls = []

        def slow_first_call():
            if not calls:
                time.sleep(0.2)
            calls.append(1)

        assert benchmark_read(slow_first_call, repeats=3, warmup=1) < 100.0

    def test_retourne_une_duree_positive_en_ms(self):
        assert benchmark_read(lambda: sum(range(1000))) >= 0.0

    @pytest.mark.parametrize(("repeats", "warmup"), [(0, 1), (1, -1)])
    def test_parametres_invalides(self, repeats, warmup):
        with pytest.raises(ValueError):
            benchmark_read(lambda: None, repeats=repeats, warmup=warmup)
