#!/usr/bin/env python3
"""Seed MySQL V1 : jeu fictif 4 lignes / 12 arrêts / 6 véhicules / 30 trajets / 5 incidents.

Usage :
  python3 scripts/seed_db.py            # seed si la base est vide
  python3 scripts/seed_db.py --reset    # RÉINITIALISE la base (demande confirmation)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from v1.model.mysql_repository import seed_database


def main(argv):
    reset = "--reset" in argv
    if reset:
        answer = input("Réinitialiser les données MySQL (les données actuelles seront remplacées) ? [o/N] ")
        if answer.strip().lower() not in ("o", "oui", "y", "yes"):
            print("Annulé.")
            return 1
    # L'utilisateur a confirme au clavier ci-dessus : reset production autorise.
    result = seed_database(reset=reset, allow_production_reset=reset)
    print(result)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
