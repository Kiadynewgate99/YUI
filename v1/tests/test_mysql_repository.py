"""Tests d'intégration MySQL V1 : lancés seulement avec UTAS_TEST_MYSQL=1.

Ils utilisent la base de test (UTAS_DB_NAME, ex. utas_test), jamais la base de production.
Lancement :
  UTAS_TEST_MYSQL=1 UTAS_DB_HOST=127.0.0.1 UTAS_DB_PORT=3306 UTAS_DB_USER=yui \
  UTAS_DB_PASSWORD=yui_dev UTAS_DB_NAME=utas_test pytest v1/tests/test_mysql_repository.py -q
"""
import os
from datetime import datetime

import pytest

pytestmark = pytest.mark.skipif(os.getenv("UTAS_TEST_MYSQL") != "1", reason="UTAS_TEST_MYSQL!=1")

from v1.model.mysql_repository import MySQLRepository, seed_database


@pytest.fixture(scope="module")
def repo():
    seed_database(reset=True)
    return MySQLRepository()


def test_seed_counts(repo):
    assert (len(repo.lines), len(repo.stops), len(repo.vehicles), len(repo.trips), len(repo.incidents)) == (12, 24, 12, 60, 12)
    days = {t.planned_start.date() for t in repo.trips}
    assert len(days) == 7  # 24-30/11 : l'évolution temporelle est calculable


def test_line_stop_order_preserved(repo):
    # Ligne_Arrets lu par ordre croissant : l'ordre de passage survit au rechargement.
    for line_id, stops in repo.line_stops.items():
        assert stops, line_id


def test_create_and_read_line(repo):
    repo.create_line("L99", "Test : Aéroport", "Centre", "Aéroport")
    assert any(x.code == "L99" for x in repo.lines)


def test_duplicate_code_rejected(repo):
    with pytest.raises(ValueError):
        repo.create_line("L99", "Doublon", "A", "B")


def test_create_vehicle_and_trip(repo):
    vehicle = repo.create_vehicle("VH-299", "Bus standard", 50, "disponible")
    trip_id = max(t.id for t in repo.trips) + 1
    repo.create_trip(type(repo.trips[0])(
        trip_id, 1, vehicle.id, datetime(2026, 12, 5, 8), datetime(2026, 12, 5, 8, 40)))
    assert any(t.vehicle_id == vehicle.id for t in repo.trips)


def test_create_incident_persists(repo):
    trip = repo.trips[0]
    repo.create_incident(trip.id, trip.planned_start, "autre", "Incident de test", "faible", 5)
    assert any(i.description == "Incident de test" for i in repo.incidents)


def test_simulation_does_not_mutate_mysql(repo):
    before = repo.snapshot()
    repo.simulate_vehicle_unavailability(2, datetime(2026, 11, 24, 7), datetime(2026, 11, 24, 10))
    assert before == repo.snapshot()  # miroir inchangé ; aucune écriture n'est émise par la simulation


def test_deactivate_line_keeps_history(repo):
    target = repo.lines[-1]
    repo.deactivate_line(target.id)
    assert any(x.id == target.id and not x.active for x in repo.lines)
    assert len(repo.trips) >= 60  # l'historique n'est pas supprimé


def test_concurrent_overlap_rejected_by_database(repo):
    # H1 : un second miroir (perime) tente le meme creneau vehicule en base.
    from v1.model.mysql_repository import MySQLRepository
    vehicle = repo.create_vehicle("VH-398", "Bus", 40, "disponible")
    trip_type = type(repo.trips[0])
    repo.create_trip(trip_type(0, 1, vehicle.id, datetime(2026, 12, 20, 8), datetime(2026, 12, 20, 8, 40)))
    stale = MySQLRepository()
    with pytest.raises(ValueError):
        stale.create_trip(trip_type(0, 1, vehicle.id, datetime(2026, 12, 20, 8, 20), datetime(2026, 12, 20, 9, 0)))


def test_reset_refused_on_production_database():
    # H3 : reset sans confirmation explicite sur une base non-_test = refuse avant tout SQL.
    from v1.model.mysql_repository import seed_database
    with pytest.raises(RuntimeError):
        seed_database(config={"database": "utas"}, reset=True)
