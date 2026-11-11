"""Configuration de la V1, lue depuis l'environnement (voir .env.example).

Aucune valeur sensible n'est codée en dur : tout passe par UTAS_*.
"""

import os
from pathlib import Path

# --- Base de données ---------------------------------------------------------
# Par défaut : MySQL. SQLite uniquement si UTAS_DB_DRIVER=sqlite (tests/dev).
DB_DRIVER = os.getenv("UTAS_DB_DRIVER", "mysql")
DB_PATH = os.getenv(
    "UTAS_DB_PATH", str(Path.home() / ".local" / "share" / "yui" / "utas.sqlite3")
)
DB_CONFIG = {
    "host": os.getenv("UTAS_DB_HOST", "127.0.0.1"),
    "port": int(os.getenv("UTAS_DB_PORT", "3306")),
    "user": os.getenv("UTAS_DB_USER", "yui"),
    "password": os.getenv("UTAS_DB_PASSWORD", ""),
    "database": os.getenv("UTAS_DB_NAME", "utas"),
}

# --- Seuils métier (règles d'anomalie et de ponctualité) ---------------------
PUNCTUALITY_THRESHOLD = int(os.getenv("UTAS_PUNCTUALITY_THRESHOLD", "10"))
LONG_TRIP_THRESHOLD = int(os.getenv("UTAS_LONG_TRIP_THRESHOLD", "20"))
MAJOR_DELAY_THRESHOLD = int(os.getenv("UTAS_MAJOR_DELAY_THRESHOLD", "30"))
RECURRING_INCIDENT_THRESHOLD = int(
    os.getenv("UTAS_RECURRING_INCIDENT_THRESHOLD", "3")
)
