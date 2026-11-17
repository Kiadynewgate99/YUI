"""Contrôleur V1 : reçoit les actions de la vue, valide via le modèle, persiste en MySQL.

Choix du repository (cahier des charges) :
- défaut            : MySQL (`UTAS_DB_DRIVER=mysql`, voir v1/config.py + .env.example)
- `UTAS_DB_DRIVER=sqlite` : SQLite jetable (dev/tests uniquement)
- `AppController(repo=...)` : injection explicite (tests unitaires avec DemoRepository)
"""
from datetime import datetime

from ..config import (
    DB_DRIVER,
    DB_PATH,
    LONG_TRIP_THRESHOLD,
    MAJOR_DELAY_THRESHOLD,
    PUNCTUALITY_THRESHOLD,
    RECURRING_INCIDENT_THRESHOLD,
)
from ..model.demo_repository import DemoRepository
from ..model.mysql_repository import MySQLRepository
from ..model.sqlite_repository import SQLiteRepository


def create_repository():
    if DB_DRIVER == "sqlite":
        return SQLiteRepository(DB_PATH)
    if DB_DRIVER == "demo":
        return DemoRepository()
    return MySQLRepository()


class AppController:
    def __init__(self, db_path=None, repo=None):
        if repo is not None:
            self.repo = repo
        elif db_path:  # compat : chemin SQLite explicite (tests/dev)
            self.repo = SQLiteRepository(db_path)
        else:
            self.repo = create_repository()
        self.thresholds = {
            "punctuality": PUNCTUALITY_THRESHOLD,
            "long_trip": LONG_TRIP_THRESHOLD,
            "major_delay": MAJOR_DELAY_THRESHOLD,
            "recurring": RECURRING_INCIDENT_THRESHOLD,
        }

    # -- lectures ------------------------------------------------------------
    def filtered_trips(self, start=None, end=None, line_id=None, vehicle_id=None):
        return self.repo.filter_trips(start, end, line_id, vehicle_id)

    def dashboard(self, start=None, end=None, line_id=None, vehicle_id=None):
        return self.repo.metrics(self.thresholds["punctuality"], start, end, line_id, vehicle_id)

    def analysis(self, start=None, end=None, line_id=None, vehicle_id=None):
        trips = self.filtered_trips(start, end, line_id, vehicle_id)
        # Analyse des lignes en pandas (groupby) ; le modèle reste la référence des formules.
        try:
            from ..analytics.pandas_analysis import analyse_lignes
            aggr = analyse_lignes(trips, self.repo.incidents, self.repo.lines, self.repo.vehicles)
            by_line, by_vehicle = aggr["delay_by_line"], aggr["delay_by_vehicle"]
            inc_by_line, ranking = aggr["incidents_by_line"], aggr["ranking"]
            heatmap = aggr["heatmap"]
            # Les lignes sans aucun trajet évaluable restent affichees a 0 (parite avec le modele).
            for line in self.repo.lines:
                by_line.setdefault(line.code, 0)
            ranking = sorted(
                ({"code": c, "mean_delay": v} for c, v in by_line.items()), key=lambda r: r["mean_delay"]
            )
        except ImportError:  # pandas absent : repli sur les calculs du modele
            by_line = self.repo.delay_by_line(trips)
            by_vehicle = self.repo.delay_by_vehicle(trips)
            inc_by_line = self.repo.incidents_by_line(trips)
            ranking = self.repo.line_ranking(trips)
            from ..analytics.pandas_analysis import heatmap_data, trips_dataframe
            heatmap = heatmap_data(trips_dataframe(trips, self.repo.lines, self.repo.vehicles))
        return {
            "metrics": self.dashboard(start, end, line_id, vehicle_id),
            "delay_by_line": by_line,
            "delay_by_vehicle": by_vehicle,
            "incidents_by_line": inc_by_line,
            "ranking": ranking,
            "heatmap": heatmap,
            "trips": trips,
        }

    def alerts(self, start=None, end=None, line_id=None, vehicle_id=None):
        # Les anomalies portent sur les trajets réels évaluables ; les filtres restreignent le périmètre lu.
        if start is None and end is None and line_id is None and vehicle_id is None:
            return self.repo.anomalies(
                self.thresholds["long_trip"], self.thresholds["major_delay"], self.thresholds["recurring"]
            )
        allowed = {t.id for t in self.filtered_trips(start, end, line_id, vehicle_id)}
        subset = DemoRepository.from_state(
            list(self.repo.lines),
            list(self.repo.stops),
            {k: list(v) for k, v in self.repo.line_stops.items()},
            list(self.repo.vehicles),
            [t for t in self.repo.trips if t.id in allowed],
            [i for i in self.repo.incidents if i.trip_id in allowed],
        )
        return subset.anomalies(
            self.thresholds["long_trip"], self.thresholds["major_delay"], self.thresholds["recurring"]
        )

    # -- écritures -----------------------------------------------------------
    def reset_demo(self):
        self.repo.reset_demo()
        return self.dashboard()

    def create_line(self, code, start, end, name=None):
        self.repo.create_line(code, name or code, start, end)
        return "Ligne créée avec succès."

    def create_stop(self, name, line_id=None, position=None, localisation=""):
        self.repo.create_stop(name, line_id, position, localisation)
        return "Arrêt enregistré avec succès."

    def create_vehicle(self, registration, kind, capacity, status="disponible"):
        self.repo.create_vehicle(registration, kind, capacity, status)
        return "Véhicule enregistré avec succès."

    def create_trip(self, trip):
        self.repo.create_trip(trip)
        return "Trajet enregistré avec succès."

    def create_incident(self, trip_id, when, type_, description, severity, duration):
        self.repo.create_incident(trip_id, when, type_, description, severity, duration)
        return "Incident enregistré avec succès."

    def update_trip(self, trip_id, actual_start=None, actual_end=None, status=None):
        self.repo.update_trip(trip_id, actual_start, actual_end, status)
        return "Trajet mis à jour avec succès."

    def deactivate_line(self, line_id):
        self.repo.deactivate_line(line_id)
        return "Ligne désactivée (historique conservé)."

    # -- simulation (lecture seule : ne modifie jamais la base) -------------
    def simulate(self):
        return self.repo.simulate_vehicle_unavailability(
            2, datetime(2026, 11, 24, 7), datetime(2026, 11, 24, 10)
        )

    def simulate_custom(self, vehicle_id, start, end, label="Perturbation personnalisée"):
        result = self.repo.simulate_vehicle_unavailability(vehicle_id, start, end)
        result["label"] = label
        return result
