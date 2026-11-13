"""Repository en mémoire : référence des règles métier de la V1.

Son état est le jeu de démonstration (`v1/data/seed.py`). Le repository
MySQL valide avec les mêmes méthodes (`validate_*`) avant d'écrire en base,
puis recharge son miroir : les vues n'ont donc qu'une seule logique à suivre.
"""

from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from statistics import mean

from ..data.seed import build_demo_state
from .entities import (
    INCIDENT_TYPES,
    SEVERITIES,
    STATUSES,
    VEHICLE_STATUSES,
    Incident,
    Line,
    Vehicle,
)


class DemoRepository:
    """Repository mémoire pour la démonstration.

    Il peut être remplacé par MySQL sans toucher aux vues.
    """

    def __init__(self):
        self._reset_memory()

    def _reset_memory(self):
        (
            self.lines,
            self.stops,
            self.line_stops,
            self.vehicles,
            self.trips,
            self.incidents,
        ) = build_demo_state()

    @classmethod
    def from_state(cls, lines, stops, line_stops, vehicles, trips, incidents):
        """Construit un repository en mémoire à partir d'un état existant.

        Sert à valider une mutation (création d'arrêt/incident, périmètre
        filtré des anomalies) sans instancier le seed complet ni muter
        le repository d'origine.
        """
        repo = cls.__new__(cls)
        repo.lines = lines
        repo.stops = stops
        repo.line_stops = line_stops
        repo.vehicles = vehicles
        repo.trips = trips
        repo.incidents = incidents
        return repo

    # -- état -----------------------------------------------------------------

    def reset_demo(self):
        self._reset_memory()

    def refresh(self):
        pass  # Mémoire pure : rien à recharger (MySQL/SQLite surchargent).

    def snapshot(self):
        return deepcopy(
            (self.lines, self.stops, self.line_stops,
             self.vehicles, self.trips, self.incidents)
        )

    def active_lines(self):
        return [x for x in self.lines if x.active]

    def available_vehicles(self):
        return [x for x in self.vehicles if x.status == "disponible"]

    # -- validations (règles métier, messages « RG-* » du cahier des charges) -

    def validate_line(self, code, start, end):
        if any(x.code == code for x in self.lines):
            raise ValueError("RG-LIG-01 : le code de ligne existe déjà.")
        if start == end:
            raise ValueError("RG-LIG-04 : départ et arrivée doivent être distincts.")

    def validate_trip(self, trip):
        if trip.status not in STATUSES:
            raise ValueError("Statut de trajet non autorisé.")
        if trip.planned_end <= trip.planned_start:
            raise ValueError("RG-TRA-03 : arrivée prévue antérieure au départ.")
        if trip.planned_end - trip.planned_start >= timedelta(hours=24):
            raise ValueError("RG-TRA-07 : trajet de 24 heures ou plus.")

        line = next((x for x in self.lines if x.id == trip.line_id), None)
        if line is None or not line.active:
            raise ValueError("RG-LIG-02 : ligne inexistante ou inactive.")

        vehicle = next((v for v in self.vehicles if v.id == trip.vehicle_id), None)
        if vehicle is None:
            raise ValueError("RG-VEH-01 : véhicule inconnu.")
        if vehicle.status in ("maintenance", "indisponible"):
            raise ValueError("RG-VEH-03 : véhicule non affectable.")

        for other in self.trips:
            if (
                other.id != trip.id
                and other.vehicle_id == trip.vehicle_id
                and other.planned_start < trip.planned_end
                and trip.planned_start < other.planned_end
            ):
                raise ValueError("RG-TRA-02 : conflit de chevauchement détecté.")

        if trip.status == "realise" and (
            trip.actual_start is None or trip.actual_end is None
        ):
            raise ValueError("RG-TRA-04 : horaires réels obligatoires.")

    # -- lectures et indicateurs ----------------------------------------------

    def filter_trips(self, start=None, end=None, line_id=None, vehicle_id=None,
                     trips=None):
        result = list(self.trips if trips is None else trips)
        if start is not None:
            result = [t for t in result if t.planned_start >= start]
        if end is not None:
            result = [t for t in result if t.planned_start < end]
        if line_id is not None:
            result = [t for t in result if t.line_id == line_id]
        if vehicle_id is not None:
            result = [t for t in result if t.vehicle_id == vehicle_id]
        return result

    def metrics(self, punctuality_threshold=10, start=None, end=None,
                line_id=None, vehicle_id=None):
        trips = self.filter_trips(start, end, line_id, vehicle_id)
        evaluated = [
            t for t in trips
            if t.status == "realise" and t.actual_start and t.actual_end
        ]
        arrival = [
            (t.actual_end - t.planned_end).total_seconds() / 60 for t in evaluated
        ]
        on_time = [x for x in arrival if x <= punctuality_threshold]
        trip_ids = {t.id for t in trips}
        return {
            "active_lines": len(self.active_lines()),
            "available_vehicles": len(self.available_vehicles()),
            "total_vehicles": len(self.vehicles),
            "planned": sum(t.status == "planifie" for t in trips),
            "completed": sum(t.status == "realise" for t in trips),
            "cancelled": sum(t.status == "annule" for t in trips),
            "total_trips": len(trips),
            "incidents": sum(1 for i in self.incidents if i.trip_id in trip_ids),
            "mean_delay": round(mean(arrival), 1) if arrival else 0,
            "punctuality": (
                round(len(on_time) / len(arrival) * 100, 1) if arrival else 0
            ),
            "cancellation_rate": (
                round(sum(t.status == "annule" for t in trips) / len(trips) * 100, 1)
                if trips else 0
            ),
        }

    def _delays(self, trips):
        return [
            (t.actual_end - t.planned_end).total_seconds() / 60
            for t in trips
            if t.status == "realise" and t.actual_start and t.actual_end
        ]

    def delay_by_line(self, trips=None):
        by = {}
        for line in self.lines:
            vals = self._delays(
                [t for t in (trips or self.trips) if t.line_id == line.id]
            )
            by[line.code] = round(mean(vals), 1) if vals else 0
        return by

    def delay_by_vehicle(self, trips=None):
        by = {}
        for vehicle in self.vehicles:
            vals = self._delays(
                [t for t in (trips or self.trips) if t.vehicle_id == vehicle.id]
            )
            by[vehicle.registration] = round(mean(vals), 1) if vals else 0
        return by

    def incidents_by_line(self, trips=None):
        allowed = None if trips is None else {t.id for t in trips}
        trip_line = {t.id: t.line_id for t in self.trips}
        code = {x.id: x.code for x in self.lines}
        counts = {x.code: 0 for x in self.lines}
        for inc in self.incidents:
            if allowed is not None and inc.trip_id not in allowed:
                continue
            line_id = trip_line.get(inc.trip_id)
            if line_id in code:
                counts[code[line_id]] += 1
        return counts

    def line_ranking(self, trips=None):
        return sorted(
            (
                {"code": code, "mean_delay": value}
                for code, value in self.delay_by_line(trips).items()
            ),
            key=lambda r: r["mean_delay"],
        )

    def anomalies(self, long_threshold=20, major_threshold=30,
                  recurring_threshold=3):
        alerts = []
        for trip in self.trips:
            if trip.actual_start and trip.actual_end:
                delay = (trip.actual_end - trip.planned_end).total_seconds() / 60
                planned = (
                    trip.planned_end - trip.planned_start
                ).total_seconds() / 60
                actual = (
                    trip.actual_end - trip.actual_start
                ).total_seconds() / 60
                if actual - planned > long_threshold:
                    alerts.append((
                        "warning", "RG-ANO-01",
                        f"Trajet {trip.id}: durée +{actual - planned:.0f} min.",
                    ))
                if delay > major_threshold:
                    alerts.append((
                        "danger", "RG-ANO-02",
                        f"Trajet {trip.id}: retard arrivée +{delay:.0f} min.",
                    ))

        counts = {v.id: 0 for v in self.vehicles}
        trip_by_id = {t.id: t for t in self.trips}
        for inc in self.incidents:
            trip = trip_by_id.get(inc.trip_id)
            if trip is not None and trip.vehicle_id in counts:
                counts[trip.vehicle_id] += 1
        registration = {v.id: v.registration for v in self.vehicles}
        for vehicle_id, n in counts.items():
            if n >= recurring_threshold:
                alerts.append((
                    "danger", "RG-ANO-03",
                    f"Vehicule {registration.get(vehicle_id, vehicle_id)}: "
                    f"{n} incidents récurrents.",
                ))
        return alerts

    # -- écritures mémoire (le repository MySQL persiste les mêmes opérations) -

    def _next_id(self, items):
        return max((x.id for x in items), default=0) + 1

    @staticmethod
    def _clean_dt(value):
        return value.replace(microsecond=0) if value is not None else None

    def create_line(self, code, name, start, end):
        self.validate_line(code, start, end)
        line = Line(self._next_id(self.lines), code, name, start, end)
        self.lines.append(line)
        self.line_stops[line.id] = []
        return line

    def create_stop(self, name, line_id=None, position=None, localisation=""):
        if not name or not name.strip():
            raise ValueError("RG-ARR-01 : nom d'arrêt requis.")
        if name in self.stops and line_id is None:
            raise ValueError("RG-ARR-02 : arrêt déjà existant.")
        if line_id is not None:
            if line_id not in self.line_stops:
                raise ValueError("RG-LIG-02 : ligne inexistante ou inactive.")
            served = self.line_stops[line_id]
            if name in served:
                raise ValueError("RG-ARR-02 : arrêt déjà desservi par cette ligne.")
            pos = position or (len(served) + 1)
            if name not in self.stops:
                self.stops.append(name)
            served.insert(max(0, min(pos - 1, len(served))), name)
        elif name not in self.stops:
            self.stops.append(name)
        return name

    def create_vehicle(self, registration, kind, capacity, status="disponible"):
        if any(v.registration == registration for v in self.vehicles):
            raise ValueError("RG-VEH-01 : immatriculation déjà utilisée.")
        if capacity <= 0:
            raise ValueError("RG-VEH-02 : capacité doit être positive.")
        if status not in VEHICLE_STATUSES:
            raise ValueError("Statut de véhicule non autorisé.")
        vehicle = Vehicle(
            self._next_id(self.vehicles), registration, kind, capacity, status
        )
        self.vehicles.append(vehicle)
        return vehicle

    def create_trip(self, trip):
        if trip.id <= 0 or any(t.id == trip.id for t in self.trips):
            trip = replace(trip, id=self._next_id(self.trips))
        trip = replace(
            trip,
            planned_start=self._clean_dt(trip.planned_start),
            planned_end=self._clean_dt(trip.planned_end),
            actual_start=self._clean_dt(trip.actual_start),
            actual_end=self._clean_dt(trip.actual_end),
        )
        self.validate_trip(trip)
        self.trips.append(trip)
        return trip

    def create_incident(self, trip_id, when, type_, description, severity,
                        duration):
        if trip_id not in {t.id for t in self.trips}:
            raise ValueError("RG-INC-01 : trajet inconnu.")
        if type_ not in INCIDENT_TYPES:
            raise ValueError("RG-INC-02 : type d'incident non autorisé.")
        if severity not in SEVERITIES:
            raise ValueError("RG-INC-02 : gravité non autorisée.")
        if duration < 0:
            raise ValueError("RG-INC-03 : durée négative.")
        if not description.strip():
            raise ValueError("RG-INC-04 : description requise.")
        incident = Incident(
            self._next_id(self.incidents), trip_id, when, type_,
            description, severity, duration,
        )
        self.incidents.append(incident)
        return incident

    def update_trip(self, trip_id, actual_start=None, actual_end=None,
                    status=None):
        current = next((t for t in self.trips if t.id == trip_id), None)
        if current is None:
            raise ValueError("Trajet inconnu.")
        updated = replace(
            current,
            actual_start=(
                current.actual_start if actual_start is None
                else self._clean_dt(actual_start)
            ),
            actual_end=(
                current.actual_end if actual_end is None
                else self._clean_dt(actual_end)
            ),
            status=current.status if status is None else status,
        )
        self.validate_trip(updated)
        idx = self.trips.index(current)
        self.trips[idx] = updated
        return updated

    def deactivate_line(self, line_id):
        line = next((x for x in self.lines if x.id == line_id), None)
        if line is None:
            raise ValueError("RG-LIG-02 : ligne inexistante.")
        line.active = False
        return line

    def simulate_vehicle_unavailability(self, vehicle_id, start, end):
        impacted = [
            t.id for t in self.trips
            if t.vehicle_id == vehicle_id
            and t.planned_start < end
            and start < t.planned_end
        ]
        return {
            "vehicle_id": vehicle_id,
            "start": start,
            "end": end,
            "impacted_trip_ids": impacted,
            "hypotheses": [
                "Les trajets historiques ne sont pas modifiés.",
                "Les trajets impactés sont seulement signalés.",
            ],
        }
