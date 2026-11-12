"""Entités métier de la V1 : dataclasses simples, sans aucune logique d'accès DB."""

from dataclasses import dataclass
from datetime import datetime

# Statuts autorisés (miroir des ENUM de db/schema.sql).
STATUSES = ("planifie", "realise", "annule", "interrompu")
VEHICLE_STATUSES = ("disponible", "en_service", "maintenance", "indisponible")
INCIDENT_TYPES = (
    "embouteillage",
    "panne",
    "difficulte_circulation",
    "arret_prolonge",
    "autre",
)
SEVERITIES = ("faible", "moyen", "eleve")


@dataclass
class Line:
    id: int
    code: str
    name: str
    start: str
    end: str
    active: bool = True


@dataclass
class Vehicle:
    id: int
    registration: str
    kind: str
    capacity: int
    status: str = "disponible"


@dataclass
class Trip:
    id: int
    line_id: int
    vehicle_id: int
    planned_start: datetime
    planned_end: datetime
    actual_start: datetime | None = None
    actual_end: datetime | None = None
    status: str = "planifie"


@dataclass
class Incident:
    id: int
    trip_id: int
    when: datetime
    type: str
    description: str
    severity: str
    duration: int
