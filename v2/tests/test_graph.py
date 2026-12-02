from v2.model.graph import Graph

def test_empty_graph(): assert Graph().bfs('A')==['A']
def test_bfs_dfs():
    g=Graph(); g.add_edge('A','B',1); g.add_edge('B','C',2); assert set(g.bfs('A'))==set(g.dfs('A'))
def test_dijkstra_path():
    g=Graph(); g.add_edge('A','B',4); g.add_edge('B','C',5); g.add_edge('A','C',20); assert g.dijkstra('A','C')==(['A','B','C'],9)
def test_unreachable(): assert Graph().dijkstra('A','Z')[0]==[]

from v1.model.service import DemoRepository
from v2.model.graph import build_graph_from_repository, greedy_assignment, greedy_assignment_trips

def test_greedy_conflict_continues_after_conflict():
    # (30,40) tient dans l'emploi du temps : il doit etre affecte malgre le conflit precedent.
    res = greedy_assignment([(0,10),(5,15),(6,20),(30,40)], ['VH-201'])
    assert res['conflict_count'] == 2
    assert (30,40) in res['assignments']['VH-201']
    assert (6,20) in res['conflicts']

def test_build_graph_from_v1_repository():
    repo = DemoRepository()
    g = build_graph_from_repository(repo)
    assert len(g.adj) == len(repo.stops) == 24
    expected_edges = sum(max(0, len(stops)-1) for stops in repo.line_stops.values())
    assert sum(len(v) for v in g.adj.values()) == expected_edges
    assert all(w > 0 for edges in g.adj.values() for _, w in edges)
    # Analakely -> Ivandry suit la L01 (3 intervalles sur 4 arrets)
    path, cost = g.dijkstra('Analakely', 'Ivandry')
    assert path == ['Analakely', 'Ambohijatovo', 'Ankorondrano', 'Ivandry']
    assert cost > 0

def test_greedy_on_real_trips_no_overlap_per_vehicle():
    repo = DemoRepository()
    available = [v for v in repo.vehicles if v.status in ('disponible', 'en_service')]
    res = greedy_assignment_trips(sorted(repo.trips, key=lambda t: t.planned_start), available)
    by_id = {t.id: t for t in repo.trips}
    assigned = [tid for ids in res['assignments'].values() for tid in ids]
    assert len(assigned) == len(set(assigned))          # aucun trajet affecte deux fois
    assert set(assigned) | set(res['conflicts']) == set(by_id)
    for ids in res['assignments'].values():
        trips = sorted((by_id[i] for i in ids), key=lambda t: t.planned_start)
        for a, b in zip(trips, trips[1:]):
            assert a.planned_end <= b.planned_start     # aucun chevauchement par vehicule

def test_graph_controller_counts_and_greedy():
    from v2.controllers.graph_controller import GraphController
    c = GraphController(repo=DemoRepository())
    counts = c.counts()
    assert counts['vertices'] == 31 and counts['edges'] == 39
    res = c.greedy()
    assert res['trips_total'] == 60 and res['vehicles_total'] == 12
    assert res['conflict_count'] == len(res['conflicts'])


def test_reference_dataset_integrity_and_weights():
    from v2.data.reference_dataset import STOPS, all_segments, segment_weight
    segs = all_segments()
    assert len(STOPS) == 31 and len(segs) == 39
    assert all(s["from"] in STOPS and s["to"] in STOPS for s in segs)
    assert all(s["distance_km"] > 0 and s["quality"] in ("bonne", "moyenne", "mauvaise") for s in segs)
    # Meme distance : mauvaise route = trajet bien plus long que bonne route.
    assert segment_weight(3.0, "bonne") < segment_weight(3.0, "moyenne") < segment_weight(3.0, "mauvaise")
    assert segment_weight(3.0, "bonne") == 6 and segment_weight(3.0, "mauvaise") == 18


def test_reference_graph_and_path_segments():
    from v2.controllers.graph_controller import GraphController
    c = GraphController(repo=DemoRepository())
    counts = c.counts()
    assert counts["vertices"] == 31 and counts["edges"] == 39
    detail = c.path_segments("Analakely", "Ivandry")
    assert detail["path"] == ["Analakely", "Antanimena", "Ankorondrano", "Ivandry"]
    assert sum(s["weight"] for s in detail["segments"]) == detail["cost"] == 16
    assert detail["distance_km"] == 5.8
    levels = c.bfs_levels("Analakely")
    assert levels["Analakely"] == 0 and levels["Ivandry"] == 3
