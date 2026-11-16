"""Jeu de données de démonstration V1 (seed appelé « étendu » dans les docs).

12 lignes, 24 arrêts, 12 véhicules, 60 trajets sur 7 jours (24-30/11/2026)
et 12 incidents. La diversité est volontaire : lignes chroniquement en retard
ou ponctuelles, véhicules mixtes, tous les types/gravités d'incident.

Les mêmes objets servent au `DemoRepository` (mémoire) et au seed MySQL,
pour que les deux représentations ne divergent jamais.
"""

from datetime import datetime, timedelta

from ..model.entities import Incident, Line, Trip, Vehicle

LINE_SPECS = [
    ("Analakely - Ivandry", "Analakely", "Ivandry"),
    ("Anosibe - Soarano", "Anosibe", "Soarano"),
    ("67Ha - Itaosy", "67Ha", "Itaosy"),
    ("Ambohipo - Tanjombato", "Ambohipo", "Tanjombato"),
    ("Analakely - Ambohijatovo", "Analakely", "Ambohijatovo"),
    ("Soarano - Ankorondrano", "Soarano", "Ankorondrano"),
    ("Ivandry - 67Ha", "Ivandry", "67Ha"),
    ("Ankorondrano - Ambohipo", "Ankorondrano", "Ambohipo"),
    ("Tanjombato - Anosibe", "Tanjombato", "Anosibe"),
    ("Analakely - 67Ha", "Analakely", "67Ha"),
    ("Soarano - Ivandry", "Soarano", "Ivandry"),
    ("Itaosy - Ambohijatovo", "Itaosy", "Ambohijatovo"),
]

STOP_NAMES = [
    "Analakely", "Ambohijatovo", "Ankorondrano", "Ivandry", "Soarano",
    "Anosibe", "67Ha", "Itaosy", "Ambohipo", "Tanjombato", "Mahamasina",
    "Andravoahangy", "Isotry", "Tsaralalana", "Behoririka", "Ankadifotsy",
    "Manjakaray", "Ambatomainty", "Ihorombe", "Ambodivona", "Mandroseza",
    "Fenoarivo", "Alarobia", "Sabotsy Namehana",
]

VEHICLE_STATUSES_SEED = [
    "disponible", "en_service", "disponible", "maintenance",
    "disponible", "en_service", "indisponible", "disponible",
    "maintenance", "en_service", "disponible", "en_service",
]

# (trajet, type, description, gravité, durée en minutes)
INCIDENT_SPECS = [
    (3, "embouteillage", "Axe bloque vers Ankorondrano", "moyen", 18),
    (8, "panne", "Panne moteur VH-204", "eleve", 35),
    (12, "difficulte_circulation", "Travaux sur la voie", "faible", 12),
    (17, "arret_prolonge", "Arret exceptionnel", "moyen", 9),
    (22, "embouteillage", "Flux dense au centre", "eleve", 42),
    (27, "panne", "Roue crevee VH-209", "moyen", 24),
    (31, "autre", "Manifestation sur le parcours", "faible", 15),
    (36, "difficulte_circulation", "Inondation legere", "eleve", 31),
    (41, "embouteillage", "Accident leger", "moyen", 20),
    (45, "arret_prolonge", "Controle technique", "faible", 11),
    (49, "panne", "Batterie vide VH-203", "eleve", 28),
    (54, "autre", "Obstacle sur la chaussee", "moyen", 16),
]


def _build_line_stops(stops):
    """Arrêts desservis par ligne, dans l'ordre de passage (indices de STOP_NAMES)."""
    s = stops
    return {
        1: [s[0], s[1], s[2], s[3]],
        2: [s[5], s[12], s[14], s[4]],
        3: [s[6], s[21], s[7]],
        4: [s[8], s[20], s[9]],
        5: [s[0], s[13], s[1]],
        6: [s[4], s[15], s[2]],
        7: [s[3], s[16], s[6]],
        8: [s[2], s[10], s[8]],
        9: [s[9], s[22], s[5]],
        10: [s[0], s[19], s[6]],
        11: [s[4], s[18], s[3]],
        12: [s[7], s[17], s[11], s[1]],
    }


def _build_trips():
    base = datetime(2026, 11, 24, 6, 0)
    trips = []
    for i in range(1, 61):
        # Pas de 5 (coprime à 12) : véhicules décorrélés des lignes.
        line_id = (i % 12) + 1
        vehicle_id = ((i * 5) % 12) + 1
        start = base + timedelta(days=(i - 1) % 7, minutes=((i - 1) // 7) * 55)
        end = start + timedelta(minutes=26 + (i % 5) * 5)

        if i <= 48:
            status = "realise"
        elif i in (50, 55):
            status = "annule"
        elif i == 58:
            status = "interrompu"
        else:
            status = "planifie"

        # Profils de retard variés : base cyclique + bonus par ligne
        # + surcharge en heure de pointe.
        peak_bonus = 8 if start.hour in (7, 8) else 0
        line_bonus = ((line_id * 7) % 9 - 4) * 2
        arrival_delay = ((i * 7) % 31) - 8 + line_bonus + peak_bonus
        depart_delay = (i % 4) * 2 - 2

        actual_start = (
            start + timedelta(minutes=depart_delay) if status == "realise" else None
        )
        actual_end = (
            end + timedelta(minutes=arrival_delay) if status == "realise" else None
        )
        trips.append(
            Trip(i, line_id, vehicle_id, start, end, actual_start, actual_end, status)
        )
    return trips


def build_demo_state():
    """Retourne (lines, stops, line_stops, vehicles, trips, incidents) du seed."""
    lines = [
        Line(i, f"L{i:02d}", name, start, end)
        for i, (name, start, end) in enumerate(LINE_SPECS, 1)
    ]
    stops = list(STOP_NAMES)
    vehicles = [
        Vehicle(
            i,
            f"VH-{200 + i}",
            "Bus standard" if i % 2 else "Minibus",
            28 + i * 2,
            VEHICLE_STATUSES_SEED[i - 1],
        )
        for i in range(1, 13)
    ]
    trips = _build_trips()
    by_id = {t.id: t for t in trips}
    incidents = [
        Incident(
            i,
            trip_id,
            by_id[trip_id].planned_start + timedelta(minutes=duration // 2),
            kind,
            description,
            severity,
            duration,
        )
        for i, (trip_id, kind, description, severity, duration) in enumerate(
            INCIDENT_SPECS, 1
        )
    ]
    return lines, stops, _build_line_stops(stops), vehicles, trips, incidents


def reset_demo_data():
    """Fabrique un DemoRepository frais (tests, scripts)."""
    # Import paresseux : demo_repository importe ce module, pas l'inverse au chargement.
    from ..model.demo_repository import DemoRepository

    return DemoRepository()
