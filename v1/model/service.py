"""Compatibilité : le modèle est désormais réparti en trois modules.

- `v1.model.entities`         : dataclasses et constantes (statuts, types…)
- `v1.model.demo_repository`  : règles métier + repository mémoire
- `v1.model.sqlite_repository`: persistance SQLite (tests/dev)

Ce module-écran conserve les anciens imports
(`from v1.model.service import DemoRepository, Trip, ...`),
utilisés notamment par la V2 et les tests.
"""

from .demo_repository import DemoRepository
from .entities import (
    INCIDENT_TYPES,
    SEVERITIES,
    STATUSES,
    VEHICLE_STATUSES,
    Incident,
    Line,
    Trip,
    Vehicle,
)
from .sqlite_repository import SQLiteRepository

__all__ = [
    "DemoRepository",
    "SQLiteRepository",
    "Line",
    "Vehicle",
    "Trip",
    "Incident",
    "STATUSES",
    "VEHICLE_STATUSES",
    "INCIDENT_TYPES",
    "SEVERITIES",
]
