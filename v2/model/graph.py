from heapq import heappush, heappop
from collections import deque

class Graph:
    def __init__(self): self.adj={}
    def add_node(self,u):
        self.adj.setdefault(u,[])
    def add_edge(self,u,v,weight):
        if weight < 0: raise ValueError('Dijkstra exige des poids positifs ou nuls.')
        self.adj.setdefault(u,[]).append((v,weight)); self.adj.setdefault(v,[])
    def neighbors(self,u): return [v for v,_ in self.adj.get(u,[])]
    def bfs(self,start):
        seen={start}; order=[]; q=deque([start])
        while q:
            u=q.popleft(); order.append(u)
            for v in self.neighbors(u):
                if v not in seen: seen.add(v); q.append(v)
        return order
    def bfs_levels(self,start):
        """Niveaux BFS : {sommet: distance en tronçons depuis start} (start = 0)."""
        level={start:0}; q=deque([start])
        while q:
            u=q.popleft()
            for v in self.neighbors(u):
                if v not in level: level[v]=level[u]+1; q.append(v)
        return level
    def dfs(self,start):
        seen=set(); order=[]; stack=[start]
        while stack:
            u=stack.pop()
            if u in seen: continue
            seen.add(u); order.append(u); stack.extend(reversed(self.neighbors(u)))
        return order
    def dijkstra_distances(self,start):
        """Distances minimales depuis start vers tous les sommets atteignables {sommet: cout}."""
        dist={start:0}; heap=[(0,start)]
        while heap:
            cost,u=heappop(heap)
            if cost!=dist.get(u): continue
            for v,w in self.adj.get(u,[]):
                cand=cost+w
                if cand<dist.get(v,float('inf')): dist[v]=cand; heappush(heap,(cand,v))
        return dist
    def dijkstra(self,start,goal):
        dist={start:0}; prev={}; heap=[(0,start)]
        while heap:
            cost,u=heappop(heap)
            if cost!=dist[u]: continue
            if u==goal: break
            for v,w in self.adj.get(u,[]):
                cand=cost+w
                if cand<dist.get(v,float('inf')): dist[v]=cand; prev[v]=u; heappush(heap,(cand,v))
        if goal not in dist: return [], float('inf')
        path=[]; u=goal
        while True:
            path.append(u)
            if u==start: break
            u=prev[u]
        return path[::-1], dist[goal]

def demo_graph():
    g=Graph(); edges=[('Analakely','Ambohijatovo',4),('Ambohijatovo','Ankorondrano',7),('Ankorondrano','Ivandry',7),('Analakely','Soarano',5),('Soarano','Ivandry',18),('Ambohijatovo','Soarano',9),('Ivandry','67Ha',6),('67Ha','Itaosy',8)]
    for e in edges: g.add_edge(*e)
    return g

def greedy_assignment(trips, vehicles):
    """Affectation gloutonne d'intervalles (start, end) a des vehicules.

    Tri par debut, premier vehicule libre (dernier creneau termine avant le depart).
    Contrairement a l'ancienne version, un conflit n'arrete pas le balayage : le
    trajet en conflit est liste dans 'conflicts' et les suivants sont traites.
    Retour : {'assignments': {vehicule: [intervalles]}, 'conflicts': [intervalles],
    'conflict_count': int}.
    """
    assignments={v:[] for v in vehicles}; last_end={v:None for v in vehicles}; conflicts=[]
    for trip in sorted(trips,key=lambda x:x[0]):
        chosen=next((v for v in vehicles if last_end[v] is None or last_end[v] <= trip[0]),None)
        if chosen is None:
            conflicts.append(trip); continue
        assignments[chosen].append(trip); last_end[chosen]=trip[1]
    return {'conflicts':conflicts,'conflict_count':len(conflicts),'assignments':assignments}


def greedy_assignment_trips(trips, vehicles):
    """Affectation gloutonne de Trip reels (planned_start/planned_end) a des Vehicle.

    Meme strategie que greedy_assignment, sur les objets du modele V1.
    Retour : {'assignments': {immatriculation: [trip_ids]}, 'conflicts': [trip_ids],
    'conflict_count': int, 'busy_minutes': {immatriculation: minutes}}.
    """
    assignments={v.registration:[] for v in vehicles}
    last_end={v.registration:None for v in vehicles}; conflicts=[]; busy={v.registration:0 for v in vehicles}
    for trip in sorted(trips, key=lambda t:(t.planned_start, t.planned_end)):
        # Equilibrage : parmi les vehicules libres, le moins charge (sinon le 1er prend tout quand les trajets ne se chevauchent pas).
        free=[v for v in vehicles if last_end[v.registration] is None or last_end[v.registration] <= trip.planned_start]
        chosen=min(free, key=lambda v: busy[v.registration]) if free else None
        if chosen is None:
            conflicts.append(trip.id); continue
        assignments[chosen.registration].append(trip.id)
        last_end[chosen.registration]=trip.planned_end
        busy[chosen.registration]+=int((trip.planned_end-trip.planned_start).total_seconds()//60)
    return {'assignments':assignments,'conflicts':conflicts,'conflict_count':len(conflicts),'busy_minutes':busy}


def build_graph_from_repository(repo):
    """Construit le graphe V2 depuis les donnees V1 (repository Demo/MySQL/SQLite).

    Sommets : les arrets du repository, dans leur ordre.
    Aretes orientees : paires d'arrets consecutifs de chaque ligne (line_stops ordonne).
    Poids d'une arete : duree mediane des trajets de la ligne divisee par le nombre
    d'intervalles de la ligne (minimum 1 min) ; a defaut de trajet, 10 min par defaut.
    C'est une estimation documentee : un Trajet V1 ne descend pas aux arrets intermediaires.
    """
    from statistics import median
    g=Graph()
    for stop in repo.stops: g.add_node(stop)
    durations={}
    for t in repo.trips:
        durations.setdefault(t.line_id,[]).append((t.planned_end-t.planned_start).total_seconds()/60)
    for line in repo.lines:
        stops=repo.line_stops.get(line.id,[])
        if len(stops)<2: continue
        med=median(durations[line.id]) if durations.get(line.id) else 10*(len(stops)-1)
        weight=max(1, round(med/(len(stops)-1)))
        for a,b in zip(stops, stops[1:]):
            g.add_edge(a,b,weight)
    return g


def build_reference_graph():
    """Graphe construit depuis le dataset de référence V2 (arrêts réels, distances, qualité).

    Sommets : les 31 arrêts du dataset. Arêtes orientées : les 39 tronçons des lignes,
    pondérées par temps de parcours estimé (distance / vitesse selon qualité de route).
    Voir v2/data/reference_dataset.py pour les sources et la formule.
    """
    from v2.data.reference_dataset import all_segments, stop_names
    g = Graph()
    for name in stop_names():
        g.add_node(name)
    for seg in all_segments():
        g.add_edge(seg["from"], seg["to"], seg["weight"])
    return g
