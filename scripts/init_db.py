#!/usr/bin/env python3
"""Initialise la base MySQL V1 (6 tables du schéma). Idempotent.

Usage : python3 scripts/init_db.py
Configuration via variables d'environnement (voir .env.example).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from v1.model.mysql_repository import init_schema


def main():
    result = init_schema()
    print(f"Base {result['database']} : {result['tables']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
