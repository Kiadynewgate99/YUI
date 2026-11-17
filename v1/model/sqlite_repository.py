"""Persistance SQLite jetable, pour les tests et le développement uniquement.

La référence du cahier des charges est MySQL (`mysql_repository.py`) ;
ce repository partage les mêmes règles via `DemoRepository`.
"""

import sqlite3
from datetime import datetime
from pathlib import Path

from .demo_repository import DemoRepository
from .entities import Incident, Line, Trip, Vehicle

_TABLES = ("lines", "stops", "line_stops", "vehicles", "trips", "incidents")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS lines (
    id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
    start TEXT NOT NULL, end TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS stops (name TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS line_stops (
    line_id INTEGER NOT NULL, stop_name TEXT NOT NULL,
    position INTEGER NOT NULL, PRIMARY KEY (line_id, stop_name)
);
CREATE TABLE IF NOT EXISTS vehicles (
    id INTEGER PRIMARY KEY, registration TEXT UNIQUE NOT NULL,
    kind TEXT NOT NULL, capacity INTEGER NOT NULL, status TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS trips (
    id INTEGER PRIMARY KEY, line_id INTEGER NOT NULL, vehicle_id INTEGER NOT NULL,
    planned_start TEXT NOT NULL, planned_end TEXT NOT NULL,
    actual_start TEXT, actual_end TEXT, status TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS incidents (
    id INTEGER PRIMARY KEY, trip_id INTEGER NOT NULL, event_time TEXT NOT NULL,
    type TEXT NOT NULL, description TEXT NOT NULL, severity TEXT NOT NULL,
    duration INTEGER NOT NULL
);
"""


def _iso(value):
    return value.isoformat() if value else None


def _parse(value):
    return datetime.fromisoformat(value) if value else None


class SQLiteRepository(DemoRepository):
    """Miroir mémoire persisté dans un fichier SQLite local."""

    def __init__(self, db_path):
        self.db_path = str(Path(db_path).expanduser())
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
        super().__init__()
        if self._is_empty():
            self._save()
        else:
            self._load()

    def _db(self):
        return sqlite3.connect(self.db_path)

    def _init_db(self):
        with self._db() as db:
            db.executescript(_SCHEMA)

    def _is_empty(self):
        with self._db() as db:
            return db.execute("SELECT COUNT(*) FROM lines").fetchone()[0] == 0

    def _save(self):
        with self._db() as db:
            for table in _TABLES:
                db.execute(f"DELETE FROM {table}")
            db.executemany(
                "INSERT INTO lines VALUES (?,?,?,?,?,?)",
                [(x.id, x.code, x.name, x.start, x.end, int(x.active))
                 for x in self.lines],
            )
            db.executemany(
                "INSERT INTO stops VALUES (?)", [(x,) for x in self.stops]
            )
            db.executemany(
                "INSERT INTO line_stops VALUES (?,?,?)",
                [(line_id, stop, pos)
                 for line_id, stops in self.line_stops.items()
                 for pos, stop in enumerate(stops, 1)],
            )
            db.executemany(
                "INSERT INTO vehicles VALUES (?,?,?,?,?)",
                [(x.id, x.registration, x.kind, x.capacity, x.status)
                 for x in self.vehicles],
            )
            db.executemany(
                "INSERT INTO trips VALUES (?,?,?,?,?,?,?,?)",
                [(x.id, x.line_id, x.vehicle_id, _iso(x.planned_start),
                  _iso(x.planned_end), _iso(x.actual_start), _iso(x.actual_end),
                  x.status) for x in self.trips],
            )
            db.executemany(
                "INSERT INTO incidents VALUES (?,?,?,?,?,?,?)",
                [(x.id, x.trip_id, _iso(x.when), x.type, x.description,
                  x.severity, x.duration) for x in self.incidents],
            )

    def _load(self):
        with self._db() as db:
            self.lines = [
                Line(row[0], row[1], row[2], row[3], row[4], active=bool(row[5]))
                for row in db.execute(
                    "SELECT id, code, name, start, end, active FROM lines"
                )
            ]
            self.stops = [
                row[0] for row in db.execute("SELECT name FROM stops ORDER BY rowid")
            ]
            self.line_stops = {}
            for line_id, stop, _pos in db.execute(
                "SELECT line_id, stop_name, position FROM line_stops "
                "ORDER BY line_id, position"
            ):
                self.line_stops.setdefault(line_id, []).append(stop)
            self.vehicles = [
                Vehicle(*row)
                for row in db.execute(
                    "SELECT id, registration, kind, capacity, status FROM vehicles"
                )
            ]
            self.trips = [
                Trip(row[0], row[1], row[2], _parse(row[3]), _parse(row[4]),
                     _parse(row[5]), _parse(row[6]), row[7])
                for row in db.execute(
                    "SELECT id, line_id, vehicle_id, planned_start, planned_end, "
                    "actual_start, actual_end, status FROM trips"
                )
            ]
            self.incidents = [
                Incident(row[0], row[1], _parse(row[2]), row[3], row[4],
                         row[5], row[6])
                for row in db.execute(
                    "SELECT id, trip_id, event_time, type, description, "
                    "severity, duration FROM incidents"
                )
            ]

    def refresh(self):
        self._load()

    def reset_demo(self):
        self._reset_memory()
        self._save()

    def create_line(self, code, name, start, end):
        self.validate_line(code, start, end)
        new_id = max((x.id for x in self.lines), default=0) + 1
        self.lines.append(Line(new_id, code, name, start, end))
        self.line_stops[new_id] = []
        self._save()
        return self.lines[-1]

    def create_trip(self, trip):
        self.validate_trip(trip)
        self.trips.append(trip)
        self._save()
        return trip
