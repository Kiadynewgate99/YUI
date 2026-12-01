"""Contrôleur V2 : lit les données V1 (MySQL par défaut) et expose graphe + algorithmes.

La V2 ne possède pas de base propre : elle consomme le repository V1
(lines/stops/line_stops/trips/vehicles), exactement comme prévu par la gate V2.
"""
from v1.controllers.app_controller import AppController
from v2.data.reference_dataset import LINES, STOPS, segment_map, stop_coordinates, stop_names
from v2.model.graph import build_reference_graph, greedy_assignment_trips


class GraphController:
    def __init__(self, repo=None, controller=None):
        self.controller = controller or AppController(repo=repo)
        self.repo = self.controller.repo
        # Graphe construit sur le dataset de reference V2 (arrets reels, distances, qualite).
        # Les trajets/vehicules du glouton restent ceux de la base V1 (meme codes de lignes).
        self.graph = build_reference_graph()
        self._segments = segment_map()

    # -- inventaire du graphe -------------------------------------------------
    def counts(self):
        return {
            "vertices": len(self.graph.adj),
            "edges": sum(len(v) for v in self.graph.adj.values()),
            "stops": stop_names(),
        }

    def rebuild(self):
        self.repo.refresh()
        self.graph = build_reference_graph()
        return self.counts()

    def stop_coordinates(self):
        return stop_coordinates()

    def path_segments(self, start, goal):
        """Detail tronçon par tronçon du plus court chemin : distance, qualité, poids."""
        result = self.shortest_path(start, goal)
        rows = []
        for a, b in zip(result["path"], result["path"][1:]):
            seg = self._segments.get((a, b))
            rows.append({
                "from": a, "to": b,
                "distance_km": seg["distance_km"] if seg else None,
                "quality": seg["quality"] if seg else "inconnue",
                "line": seg["line"] if seg else "?",
                "weight": seg["weight"] if seg else None,
            })
        result["segments"] = rows
        result["distance_km"] = round(sum(r["distance_km"] or 0 for r in rows), 1) if rows else 0
        return result

    def bfs_levels(self, start):
        return self.graph.bfs_levels(start)

    # -- algorithmes ------------------------------------------------------------
    def bfs(self, start):
        return self.graph.bfs(start)

    def dfs(self, start):
        return self.graph.dfs(start)

    def shortest_path(self, start, goal):
        path, cost = self.graph.dijkstra(start, goal)
        return {"path": path, "cost": cost, "reachable": bool(path)}

    def node_details(self, name, start=None):
        """Detail d'un sommet du graphe de reference : zone, lignes, degres, BFS/Dijkstra depuis start."""
        if name not in STOPS:
            raise ValueError(f"Arret inconnu : {name}")
        lat, lon, zone = STOPS[name]
        serving = [f"{line['code']} ({line['name']})" for line in LINES if name in line["stops"]]
        out_edges = self.graph.adj.get(name, [])
        in_degree = sum(1 for edges in self.graph.adj.values() for (dest, _w) in edges if dest == name)
        details = {
            "name": name, "zone": zone, "lat": lat, "lon": lon,
            "serving_lines": serving,
            "degree_out": len(out_edges), "degree_in": in_degree,
            "neighbors": [dest for dest, _w in out_edges],
        }
        if start is not None:
            levels = self.graph.bfs_levels(start)
            details["bfs_level"] = levels.get(name)
            details["bfs_rank"] = (self.graph.bfs(start).index(name) + 1) if name in levels else None
            details["dijkstra_cost"] = self.graph.dijkstra_distances(start).get(name)
        return details

    def greedy(self):
        """Affectation gloutonne des trajets réels aux véhicules affectables."""
        available = [v for v in self.repo.vehicles if v.status in ("disponible", "en_service")]
        trips = sorted(self.repo.trips, key=lambda t: (t.planned_start, t.planned_end))
        result = greedy_assignment_trips(trips, available)
        result["vehicles_total"] = len(self.repo.vehicles)
        result["vehicles_used"] = len(available)
        result["trips_total"] = len(trips)
        return result
