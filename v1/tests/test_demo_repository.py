"""Tests unitaires du DemoRepository : règles métier, indicateurs, CRUD mémoire.

Le repository est reconstruit pour chaque test (fixture `repo`) : les tests
peuvent muter leur instance sans se polluer mutuellement.
"""

from datetime import datetime

import pytest

from v1.analytics.pandas_analysis import analyse_lignes
from v1.controllers.app_controller import AppController
from v1.model.service import DemoRepository, Trip


@pytest.fixture()
def repo():
    return DemoRepository()


def _trip(trip_id=99, line_id=1, vehicle_id=1, start=None, end=None):
    """Trajet de test par défaut : le 01/12/2026, 08:00 -> 08:30."""
    return Trip(
        trip_id,
        line_id,
        vehicle_id,
        start or datetime(2026, 12, 1, 8),
        end or datetime(2026, 12, 1, 8, 30),
    )


# -- validation des lignes -----------------------------------------------------


def test_create_line_unique(repo):
    repo.validate_line("L99", "A", "B")  # Ne lève pas.


def test_duplicate_line_rejected(repo):
    with pytest.raises(ValueError):
        repo.validate_line("L01", "A", "B")


# -- validation des trajets ----------------------------------------------------


def test_valid_trip(repo):
    repo.validate_trip(_trip())  # Ne lève pas.


def test_unavailable_vehicle_rejected(repo):
    # VH-207 est indisponible dans le seed.
    with pytest.raises(ValueError):
        repo.validate_trip(_trip(vehicle_id=7))


def test_overlap_rejected(repo):
    # Chevauche le trajet 36 du VH-201 (10:35-11:06 le 24/11).
    trip = _trip(
        start=datetime(2026, 11, 24, 10, 40),
        end=datetime(2026, 11, 24, 11, 0),
    )
    with pytest.raises(ValueError):
        repo.validate_trip(trip)


def test_invalid_time_rejected(repo):
    trip = _trip(
        start=datetime(2026, 12, 1, 9),
        end=datetime(2026, 12, 1, 8),
    )
    with pytest.raises(ValueError):
        repo.validate_trip(trip)


def test_unknown_vehicle_is_value_error_not_stop_iteration(repo):
    with pytest.raises(ValueError):
        repo.validate_trip(_trip(vehicle_id=999))


# -- indicateurs ---------------------------------------------------------------


def test_real_trip_metrics(repo):
    assert repo.metrics()["completed"] == 48


def test_cancelled_excluded(repo):
    assert repo.metrics()["cancelled"] == 2


def test_empty_statistics_safe(repo):
    repo.trips = []
    assert repo.metrics()["punctuality"] == 0.0


def test_metrics_filter_by_period(repo):
    metrics = repo.metrics(
        start=datetime(2026, 11, 25), end=datetime(2026, 11, 26)
    )
    assert metrics["total_trips"] == 9
    assert metrics["completed"] == 7
    assert metrics["cancelled"] == 0


def test_metrics_filter_by_line(repo):
    metrics = repo.metrics(line_id=1)
    expected = sum(1 for t in repo.trips if t.line_id == 1)
    assert metrics["total_trips"] == expected


def test_delay_by_line_and_ranking(repo):
    by_line = repo.delay_by_line()
    assert set(by_line) == {f"L{i:02d}" for i in range(1, 13)}

    ranking = repo.line_ranking()
    assert ranking[0]["mean_delay"] <= ranking[-1]["mean_delay"]
    assert ranking[0]["code"] in by_line


def test_delay_by_vehicle_and_incidents_by_line(repo):
    assert set(repo.delay_by_vehicle()) == {f"VH-{200 + i}" for i in range(1, 13)}
    assert sum(repo.incidents_by_line().values()) == 12


# -- anomalies et simulation ---------------------------------------------------


def test_major_delay_alert(repo):
    assert any(a[1] == "RG-ANO-02" for a in repo.anomalies())


def test_recurring_incident_rule(repo):
    repo.incidents += [repo.incidents[0], repo.incidents[0]]
    assert any(a[1] == "RG-ANO-03" for a in repo.anomalies())


def test_simulation_does_not_mutate_history(repo):
    before = repo.snapshot()
    repo.simulate_vehicle_unavailability(
        2, datetime(2026, 11, 24, 7), datetime(2026, 11, 24, 10)
    )
    assert before == repo.snapshot()


# -- CRUD mémoire --------------------------------------------------------------


def test_create_vehicle_duplicate_and_capacity(repo):
    with pytest.raises(ValueError):
        repo.create_vehicle("VH-201", "Bus", 40)  # Immatriculation déjà utilisée.

    with pytest.raises(ValueError):
        repo.create_vehicle("VH-299", "Bus", 0)  # Capacité non positive.


def test_create_stop_duplicate_on_line_rejected(repo):
    first_stop = repo.line_stops[1][0]
    with pytest.raises(ValueError):
        repo.create_stop(first_stop, line_id=1)


def test_update_trip_realised_requires_real_times(repo):
    planned = next(t for t in repo.trips if t.status == "planifie")
    with pytest.raises(ValueError):
        repo.update_trip(planned.id, actual_start=None, status="realise")


def test_deactivate_line_excluded_from_active(repo):
    repo.deactivate_line(1)
    assert repo.metrics()["active_lines"] == 11
    assert any(x.id == 1 and not x.active for x in repo.lines)


def test_create_trip_normalizes_microseconds(repo):
    trip = Trip(
        0, 1, 1,
        datetime(2026, 12, 2, 8, 0, 0, 123456),
        datetime(2026, 12, 2, 8, 30, 0, 654321),
    )
    created = repo.create_trip(trip)
    assert created.planned_start.microsecond == 0
    assert created.planned_end.microsecond == 0
    assert created.id > 0


# -- analyse pandas (doit recouper les calculs du modèle) ----------------------


def test_pandas_analysis_matches_model(repo):
    result = analyse_lignes(repo.trips, repo.incidents, repo.lines, repo.vehicles)
    assert result["delay_by_line"] == repo.delay_by_line()
    assert result["delay_by_vehicle"] == repo.delay_by_vehicle()
    assert result["incidents_by_line"] == repo.incidents_by_line()
    assert result["ranking"][0]["code"] == repo.line_ranking()[0]["code"]
    assert len(result["dataframe"]) == 60


def test_controller_analysis_uses_pandas(repo):
    controller = AppController(repo=repo)
    analysis = controller.analysis()
    assert analysis["delay_by_line"]["L03"] == 8.0
    assert analysis["ranking"][-1]["code"] == "L05"


def test_pandas_heatmap_line_by_hour(repo):
    result = analyse_lignes(repo.trips, repo.incidents, repo.lines, repo.vehicles)
    heatmap = result["heatmap"]
    assert heatmap["index"] == [f"L{i:02d}" for i in range(1, 13)]
    assert heatmap["columns"] == ["06-07h", "07-08h", "08-09h", "09h+"]
    # L11 en 08-09h : cellule la plus chaude (le trajet 23, +33 min, domine L04).
    assert heatmap["values"][10][2] == 32.0
    # L01 : aucun trajet évaluable entre 07-08h.
    assert heatmap["values"][0][1] is None
