"""Pont SQLite -> CSV pour le Projet 02 (export depuis le cache local coros-mcp).

Lit la base SQLite créée par l'outil communautaire `cygnusb/coros-mcp`
(~/.config/coros-mcp/cache.db par défaut, ouverte en lecture seule) et génère deux fichiers CSV
directement compatibles avec le mode `custom_csv` du notebook 02 :
  - activities.csv
  - wellness.csv

La logique de lecture est dans `sportsde.coros` (réutilisée par le pipeline du projet 05).
Prérequis : `pip install -e .` depuis la racine du dépôt.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from sportsde.coros import DEFAULT_COROS_DB, read_coros_activities, read_coros_wellness


def export_coros_cache(db_path: Path, out_dir: Path) -> tuple[int, int]:
    """Extrait les tables SQLite de coros-mcp vers activities.csv et wellness.csv."""
    activities = read_coros_activities(db_path)
    wellness = read_coros_wellness(db_path)

    out_dir.mkdir(parents=True, exist_ok=True)
    activities.to_csv(out_dir / "activities.csv", index=False)
    wellness.to_csv(out_dir / "wellness.csv", index=False)

    print(f"Export terminé vers : {out_dir.resolve()}")
    print(f"  - activities.csv : {len(activities)} séances")
    if len(wellness):
        print(f"  - wellness.csv   : {len(wellness)} jours ({wellness['date'].iloc[0]} -> {wellness['date'].iloc[-1]})")
    else:
        print("  - wellness.csv   : 0 jour")
    return len(activities), len(wellness)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Exporte le cache SQLite coros-mcp vers activities.csv et wellness.csv."
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_COROS_DB,
        help=f"Chemin vers cache.db de coros-mcp (défaut : {DEFAULT_COROS_DB})",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("data/coros"),
        help="Dossier de sortie pour activities.csv et wellness.csv (défaut : data/coros)",
    )
    args = parser.parse_args()
    export_coros_cache(args.db, args.out)


if __name__ == "__main__":
    main()
