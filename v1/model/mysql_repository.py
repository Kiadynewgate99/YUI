"""Repository MySQL V1 (cahier des charges : le Model accède à MySQL).

Toutes les requêtes sont paramétrées (%s). Les mutations valident avec les règles
du DemoRepository, écrivent en MySQL en une transaction, puis rechargent le miroir
mémoire depuis la base : l'affichage ne peut donc pas diverger de MySQL.
"""
import re
from dataclasses import replace
from pathlib import Path

from ..config import DB_CONFIG
from ..db.connection import connect_mysql
from .demo_repository import DemoRepository
from .entities import Incident, Line, Trip, Vehicle

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
DB_NAME_RE = re.compile(r"^[A-Za-z0-9_]+$")


def _config(override=None):
    cfg = dict(DB_CONFIG)
    if override:
        cfg.update(override)
    name = str(cfg.get("database", ""))
    # Liste blanche : le nom de base est un identifiant SQL, jamais une valeur libre.
    if not DB_NAME_RE.match(name) or not (name == "utas" or name.endswith("_test")):
        raise RuntimeError(f"Nom de base non autorise : {name!r} (bases acceptees : utas, *_test)")
    return cfg


def _connect(config=None, with_db=True):
    cfg = _config(config)
    if not with_db:
        cfg.pop("database", None)
    return connect_mysql(cfg)


def init_schema(config=None):
    """Crée la base (si absente) puis les 6 tables du schéma. Idempotent."""
    cfg = _config(config)
    conn = _connect(cfg, with_db=False)
    try:
        cur = conn.cursor()
        cur.execute(
            f"CREATE DATABASE IF NOT EXISTS `{cfg['database']}` "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
        conn.commit()
        cur.close()
    finally:
        conn.close()

    conn = _connect(cfg)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT COUNT(*) FROM information_schema.TABLES "
            "WHERE TABLE_SCHEMA=%s AND TABLE_NAME='Lignes'",
            (cfg["database"],),
        )
        if cur.fetchone()[0]:
            cur.close()
            return {"database": cfg["database"], "tables": "déjà présentes"}
        sql = SCHEMA_PATH.read_text(encoding="utf-8")
        statements = [s.strip() for s in sql.split(";") if s.strip()]
        for statement in statements:
            upper = statement.upper().lstrip()
            if upper.startswith("CREATE DATABASE") or upper.startswith("USE "):
                continue
            cur.execute(statement)
        conn.commit()
        cur.close()
        return {"database": cfg["database"], "tables": "créées (6)"}
    finally:
        conn.close()


def _insert_seed(cur, seed):
    """Insère un DemoRepository dans MySQL, dans l'ordre des clés étrangères."""
    for line in seed.lines:
        cur.execute(
            "INSERT INTO Lignes (id, code, nom, point_depart, point_arrivee, actif) VALUES (%s,%s,%s,%s,%s,%s)",
            (line.id, line.code, line.name, line.start, line.end, int(line.active)),
        )
    stop_ids = {}
    for idx, name in enumerate(seed.stops, 1):
        cur.execute(
            "INSERT INTO Arrets (id, nom, localisation, actif) VALUES (%s,%s,%s,1)",
            (idx, name, f"{name} (arrêt fictif)"),
        )
        stop_ids[name] = idx
    for line_id, stops in seed.line_stops.items():
        for pos, stop_name in enumerate(stops, 1):
            cur.execute(
                "INSERT INTO Ligne_Arrets (ligne_id, arret_id, ordre) VALUES (%s,%s,%s)",
                (line_id, stop_ids[stop_name], pos),
            )
    for v in seed.vehicles:
        cur.execute(
            "INSERT INTO Vehicules (id, immatriculation, type, capacite, statut) VALUES (%s,%s,%s,%s,%s)",
            (v.id, v.registration, v.kind, v.capacity, v.status),
        )
    for t in seed.trips:
        cur.execute(
            "INSERT INTO Trajets (id, ligne_id, vehicule_id, date_trajet, depart_prevu, arrivee_prevue, "
            "depart_reel, arrivee_reelle, statut) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            (t.id, t.line_id, t.vehicle_id, t.planned_start.date(), t.planned_start, t.planned_end,
             t.actual_start, t.actual_end, t.status),
        )
    for inc in seed.incidents:
        cur.execute(
            "INSERT INTO Incidents (id, trajet_id, date_heure, type, description, gravite, duree_minutes) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s)",
            (inc.id, inc.trip_id, inc.when, inc.type, inc.description, inc.severity, inc.duration),
        )


def seed_database(config=None, reset=False, allow_production_reset=False):
    """Seed MySQL depuis le DemoRepository. reset=True vide d'abord (confirmation côté appelant).

    Garde-fou anti-accident (aléa H3) : un reset sur une base qui ne se termine pas par
    `_test` exige allow_production_reset=True (confirmation UI ou script explicite).
    Pendant un reset, les tables sont verrouillées en écriture (aléa H6).
    """
    import os

    cfg = _config(config)
    if reset and not cfg["database"].endswith("_test") and not allow_production_reset \
            and os.getenv("UTAS_ALLOW_RESET") != "1":
        raise RuntimeError(
            f"Reset refuse sur la base '{cfg['database']}' : confirmez via l'interface "
            "ou UTAS_ALLOW_RESET=1 (les bases *_test sont libres)."
        )
    init_schema(cfg)
    seed = DemoRepository()
    conn = _connect(cfg)
    locked = False
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT COUNT(*) AS n FROM Lignes")
        count = cur.fetchone()["n"]
        if count and not reset:
            cur.close()
            return {"seeded": False, "existing_lines": count}
        if reset:
            cur.execute(
                "LOCK TABLES Lignes WRITE, Arrets WRITE, Ligne_Arrets WRITE, "
                "Vehicules WRITE, Trajets WRITE, Incidents WRITE"
            )
            locked = True
            for table in ("Incidents", "Trajets", "Ligne_Arrets", "Arrets", "Vehicules", "Lignes"):
                cur.execute(f"DELETE FROM {table}")
        if reset or not count:
            _insert_seed(cur, seed)
        conn.commit()
        if locked:
            cur.execute("UNLOCK TABLES")
            locked = False
        cur.execute("SELECT COUNT(*) AS n FROM Trajets")
        trips = cur.fetchone()["n"]
        cur.close()
        return {"seeded": True, "trips": trips}
    except Exception:
        conn.rollback()
        raise
    finally:
        if locked:
            try:
                c2 = conn.cursor()
                c2.execute("UNLOCK TABLES")
                c2.close()
            except Exception:
                pass
        conn.close()


class MySQLRepository(DemoRepository):
    """Miroir mémoire du DemoRepository, persisté dans MySQL (référence cahier des charges)."""

    def __init__(self, config=None):
        self._cfg = _config(config)
        init_schema(self._cfg)
        seed_database(self._cfg, reset=False)
        DemoRepository.__init__(self)  # état temporaire, remplacé par _load()
        self._load()

    # -- chargement ---------------------------------------------------------
    def _load(self):
        conn = _connect(self._cfg)
        try:
            cur = conn.cursor(dictionary=True)
            cur.execute("SELECT id, code, nom, point_depart, point_arrivee, actif FROM Lignes ORDER BY id")
            self.lines = [Line(r["id"], r["code"], r["nom"], r["point_depart"], r["point_arrivee"], bool(r["actif"])) for r in cur.fetchall()]
            cur.execute("SELECT id, nom FROM Arrets ORDER BY id")
            stop_rows = cur.fetchall()
            self.stops = [r["nom"] for r in stop_rows]
            stop_name = {r["id"]: r["nom"] for r in stop_rows}
            cur.execute("SELECT ligne_id, arret_id, ordre FROM Ligne_Arrets ORDER BY ligne_id, ordre")
            self.line_stops = {line.id: [] for line in self.lines}
            for r in cur.fetchall():
                self.line_stops.setdefault(r["ligne_id"], []).append(stop_name[r["arret_id"]])
            cur.execute("SELECT id, immatriculation, type, capacite, statut FROM Vehicules ORDER BY id")
            self.vehicles = [Vehicle(r["id"], r["immatriculation"], r["type"], r["capacite"], r["statut"]) for r in cur.fetchall()]
            cur.execute(
                "SELECT id, ligne_id, vehicule_id, depart_prevu, arrivee_prevue, depart_reel, arrivee_reelle, statut "
                "FROM Trajets ORDER BY id"
            )
            self.trips = [
                Trip(r["id"], r["ligne_id"], r["vehicule_id"], r["depart_prevu"], r["arrivee_prevue"],
                     r["depart_reel"], r["arrivee_reelle"], r["statut"])
                for r in cur.fetchall()
            ]
            cur.execute("SELECT id, trajet_id, date_heure, type, description, gravite, duree_minutes FROM Incidents ORDER BY id")
            self.incidents = [
                Incident(r["id"], r["trajet_id"], r["date_heure"], r["type"], r["description"], r["gravite"], r["duree_minutes"])
                for r in cur.fetchall()
            ]
            cur.close()
        finally:
            conn.close()

    def _write(self, sql, params):
        conn = _connect(self._cfg)
        try:
            cur = conn.cursor()
            cur.execute(sql, params)
            conn.commit()
            cur.close()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    # -- mutations (validation DemoRepository, puis SQL paramétré, puis reload) --
    def reset_demo(self):
        # Appele depuis l'interface apres confirmation modale explicite.
        seed_database(self._cfg, reset=True, allow_production_reset=True)
        self._load()

    def create_line(self, code, name, start, end):
        self.validate_line(code, start, end)
        new_id = self._next_id(self.lines)
        self._write(
            "INSERT INTO Lignes (id, code, nom, point_depart, point_arrivee, actif) VALUES (%s,%s,%s,%s,%s,1)",
            (new_id, code, name, start, end),
        )
        self._load()
        return self._get_one(self.lines, new_id, 'Ligne')

    def create_stop(self, name, line_id=None, position=None, localisation=""):
        """Une seule transaction : creation eventuelle de l'arret + decalage + liaison (aléa D1)."""
        # Copie superficielle : la validation calcule la position sans muter le miroir.
        probe = DemoRepository.from_state(
            self.lines, list(self.stops),
            {k: list(v) for k, v in self.line_stops.items()},
            self.vehicles, self.trips, self.incidents,
        )
        probe.create_stop(name, line_id, position, localisation)
        conn = _connect(self._cfg)
        try:
            cur = conn.cursor(dictionary=True)
            cur.execute("SELECT id FROM Arrets WHERE nom=%s", (name,))
            row = cur.fetchone()
            if row is None:
                cur.execute(
                    "INSERT INTO Arrets (nom, localisation, actif) VALUES (%s,%s,1)",
                    (name, localisation or f"{name} (arrêt fictif)"),
                )
                stop_id = cur.lastrowid
            else:
                stop_id = row["id"]  # arret existant : on l'affecte seulement a la ligne
            if line_id is not None:
                served = probe.line_stops[line_id]
                pos = served.index(name) + 1
                existing = self.line_stops.get(line_id, [])
                shifting = [(off, n) for off, n in enumerate(existing, 1) if off >= pos]
                for offset, existing_name in reversed(shifting):  # descendant : respecte UNIQUE(ligne, ordre)
                    cur.execute("SELECT id FROM Arrets WHERE nom=%s", (existing_name,))
                    existing_id = cur.fetchone()["id"]
                    cur.execute(
                        "UPDATE Ligne_Arrets SET ordre=%s WHERE ligne_id=%s AND arret_id=%s",
                        (offset + 1, line_id, existing_id),
                    )
                cur.execute(
                    "INSERT INTO Ligne_Arrets (ligne_id, arret_id, ordre) VALUES (%s,%s,%s)",
                    (line_id, stop_id, pos),
                )
            conn.commit()
            cur.close()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        self._load()
        return name

    def create_vehicle(self, registration, kind, capacity, status="disponible"):
        if any(v.registration == registration for v in self.vehicles):
            raise ValueError("RG-VEH-01 : immatriculation déjà utilisée.")
        if capacity <= 0:
            raise ValueError("RG-VEH-02 : capacité doit être positive.")
        if status not in ("disponible", "en_service", "maintenance", "indisponible"):
            raise ValueError("Statut de véhicule non autorisé.")
        new_id = self._next_id(self.vehicles)
        self._write(
            "INSERT INTO Vehicules (id, immatriculation, type, capacite, statut) VALUES (%s,%s,%s,%s,%s)",
            (new_id, registration, kind, capacity, status),
        )
        self._load()
        return self._get_one(self.vehicles, new_id, 'Vehicule')

    def refresh(self):
        """Recharge le miroir depuis MySQL (e.g. apres une modification externe)."""
        self._load()

    @staticmethod
    def _get_one(items, wanted_id, label):
        found = next((x for x in items if x.id == wanted_id), None)
        if found is None:
            raise ValueError(f"{label} enregistre mais illisible apres rechargement : rechargez la page.")
        return found

    def create_trip(self, trip):
        """Valide sur le miroir, puis re-verifie en base sous verrou vehicule (aléa H1).

        Deux instances concurrentes ne peuvent plus creer deux trajets qui se
        chevauchent : la seconde transaction attend le verrou FOR UPDATE sur le
        vehicule, relit les trajets en base, puis refuse avec RG-TRA-02.
        """
        self.validate_trip(trip)
        conn = _connect(self._cfg)
        try:
            cur = conn.cursor(dictionary=True)
            cur.execute("SELECT statut FROM Vehicules WHERE id=%s FOR UPDATE", (trip.vehicle_id,))
            row = cur.fetchone()
            if row is None:
                raise ValueError("RG-VEH-01 : vehicule inconnu.")
            if row["statut"] in ("maintenance", "indisponible"):
                raise ValueError("RG-VEH-03 : vehicule non affectable.")
            cur.execute(
                "SELECT depart_prevu, arrivee_prevue FROM Trajets WHERE vehicule_id=%s AND id<>%s",
                (trip.vehicle_id, trip.id),
            )
            for other in cur.fetchall():
                if other["depart_prevu"] < trip.planned_end and trip.planned_start < other["arrivee_prevue"]:
                    raise ValueError("RG-TRA-02 : conflit de chevauchement détecté (base).")
            cur.execute(
                "INSERT INTO Trajets (id, ligne_id, vehicule_id, date_trajet, depart_prevu, arrivee_prevue, "
                "depart_reel, arrivee_reelle, statut) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (trip.id, trip.line_id, trip.vehicle_id, trip.planned_start.date(), trip.planned_start,
                 trip.planned_end, trip.actual_start, trip.actual_end, trip.status),
            )
            if trip.id <= 0:
                trip = replace(trip, id=cur.lastrowid)
            conn.commit()
            cur.close()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        self._load()
        return self._get_one(self.trips, trip.id, "Trajet")

    def create_incident(self, trip_id, when, type_, description, severity, duration):
        probe = DemoRepository.from_state(
            self.lines, self.stops, self.line_stops,
            self.vehicles, self.trips, list(self.incidents),
        )
        incident = probe.create_incident(trip_id, when, type_, description, severity, duration)
        self._write(
            "INSERT INTO Incidents (id, trajet_id, date_heure, type, description, gravite, duree_minutes) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s)",
            (incident.id, trip_id, when, type_, description, severity, duration),
        )
        self._load()
        return self._get_one(self.incidents, incident.id, 'Incident')

    def update_trip(self, trip_id, actual_start=None, actual_end=None, status=None):
        current = next((t for t in self.trips if t.id == trip_id), None)
        if current is None:
            raise ValueError("Trajet inconnu.")
        updated = replace(
            current,
            actual_start=current.actual_start if actual_start is None else actual_start,
            actual_end=current.actual_end if actual_end is None else actual_end,
            status=current.status if status is None else status,
        )
        self.validate_trip(updated)
        self._write(
            "UPDATE Trajets SET depart_reel=%s, arrivee_reelle=%s, statut=%s WHERE id=%s",
            (updated.actual_start, updated.actual_end, updated.status, trip_id),
        )
        self._load()
        return self._get_one(self.trips, trip_id, 'Trajet')

    def deactivate_line(self, line_id):
        line = next((x for x in self.lines if x.id == line_id), None)
        if line is None:
            raise ValueError("RG-LIG-02 : ligne inexistante.")
        self._write("UPDATE Lignes SET actif=0 WHERE id=%s", (line_id,))
        self._load()
        return self._get_one(self.lines, line_id, 'Ligne')
