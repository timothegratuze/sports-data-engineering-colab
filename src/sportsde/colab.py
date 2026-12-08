"""Chargement des fichiers d'entrée personnels, en local ou sur Google Colab."""

from __future__ import annotations

from pathlib import Path


def ensure_local_file(path: str | Path, description: str) -> Path:
    """Retourne le chemin d'un fichier d'entrée, en le faisant importer sur Colab s'il est absent.

    - Fichier présent : retourné tel quel.
    - Fichier absent sur Google Colab : ouvre le sélecteur d'import et retourne le premier fichier importé.
    - Fichier absent hors Colab : lève FileNotFoundError.
    """
    path = Path(path)
    if path.exists():
        return path

    try:
        from google.colab import files  # type: ignore[import-not-found]
    except ImportError:
        raise FileNotFoundError(
            f"Fichier introuvable : {path}. Placer {description} à côté du notebook."
        ) from None

    print(f"Sélectionner {description} :")
    uploaded = files.upload()
    if not uploaded:
        raise FileNotFoundError(f"Aucun fichier importé pour {description}.")
    return Path(next(iter(uploaded)))
