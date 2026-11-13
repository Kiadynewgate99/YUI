"""Connexion à la base de données (cahier des charges : accès MySQL dans le Model).

Par défaut, `UTAS_DB_DRIVER=mysql` : l'application exige un serveur MySQL.
SQLite n'est utilisé que si `UTAS_DB_DRIVER=sqlite` est explicite (tests/dev jetables).
Aucun repli silencieux : si MySQL est injoignable, on lève RuntimeError avec la marche à suivre.
"""

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from ..config import DB_CONFIG, DB_DRIVER, DB_PATH

__all__ = [
    "MYSQL_HINT",
    "connect",
    "connect_mysql",
    "connect_sqlite",
    "mysql_cursor",
    "ping_mysql",
]

MYSQL_HINT = (
    "MySQL injoignable : lancez le serveur (ex. `docker compose up -d` ou votre "
    "service MySQL local), vérifiez UTAS_DB_HOST/UTAS_DB_PORT/UTAS_DB_USER/"
    "UTAS_DB_PASSWORD/UTAS_DB_NAME (voir .env.example), puis relancez. "
    "Initialisation : python3 scripts/init_db.py && python3 scripts/seed_db.py"
)


def connect_mysql(config=None):
    cfg = dict(DB_CONFIG if config is None else config)
    # Ne jamais bloquer le splash sur un serveur injoignable.
    cfg.setdefault("connection_timeout", 5)
    try:
        import mysql.connector
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError(
            "mysql-connector-python n'est pas installé : "
            "python3 -m pip install -r v1/requirements.txt"
        ) from exc
    try:
        return mysql.connector.connect(**cfg)
    except Exception as exc:
        raise RuntimeError(f"{MYSQL_HINT} ({exc})") from exc


def connect_sqlite(path=None):
    db_path = Path(os.getenv("UTAS_DB_PATH", path or DB_PATH)).expanduser()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(db_path)


def connect(config=None):
    """Connexion selon UTAS_DB_DRIVER (mysql par défaut)."""
    if DB_DRIVER == "sqlite":
        return connect_sqlite()
    return connect_mysql(config)


def ping_mysql(config=None):
    conn = connect_mysql(config)
    try:
        conn.ping(reconnect=False, attempts=1, delay=0)
        return True
    finally:
        conn.close()


@contextmanager
def mysql_cursor(config=None, dictionary=False):
    """Curseur MySQL transactionnel : commit au succès, rollback sur exception."""
    conn = connect_mysql(config)
    try:
        cur = conn.cursor(dictionary=dictionary)
        try:
            yield cur
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cur.close()
    finally:
        conn.close()
