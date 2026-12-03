# V2 : Algorithmique réseau (branchée sur la V1 MySQL)

Cette version suit S8 à S11 du planning : graphe orienté pondéré, parcours BFS/DFS,
Dijkstra avec reconstruction du chemin et affectation gloutonne. **Gate V2 : le graphe
est construit depuis la base V1** (mêmes données que la V1, aucune copie recodée en dur).

## Lancement

Depuis la racine du projet (même environnement MySQL que la V1) :

```bash
export UTAS_DB_DRIVER=mysql UTAS_DB_HOST=127.0.0.1 UTAS_DB_PORT=3306 UTAS_DB_USER=yui UTAS_DB_PASSWORD=yui_dev UTAS_DB_NAME=utas
python3 scripts/init_db.py && python3 scripts/seed_db.py
python3 -m v2.app
python3 -m pytest v2/tests -q
```

## Source des données

- **Dataset propre V2** (`data/reference_dataset.py`) : 31 arrêts réels d'Antananarivo
  (noms vérifiés sur les lignes taxi-be réelles, coordonnées approchées des quartiers),
  9 lignes de référence, 39 tronçons avec **distance (km)** et **qualité de route**.
- Poids d'un tronçon = temps de parcours estimé : `distance / vitesse`, avec
  bonne = 28 km/h, moyenne = 18 km/h, mauvaise = 10 km/h (minimum 1 min).
- État actuel : **31 sommets, 39 arêtes** ; depuis Analakely, 24 sommets sont atteignables
  en graphe orienté. Les trajets du glouton restent ceux de la base V1 (60 trajets).

## Ce que montre l'interface

- **KPI réels** : V et E lus dans le graphe construit en base (plus de constantes).
- **Dessin du graphe interactif** : sommets positionnés par leurs coordonnées réelles (plan), étiquettes vers l'extérieur, rangs BFS numérotés, départ en vert, destination en rouge. **Glisser pour déplacer, molette pour zoomer, bouton Recentrer** pour revenir à la vue complète. Le plus court chemin (PCC) est surligné en or avec des **flèches directionnelles** pointant vers chaque sommet cible.
- **Détails par nœud** : un clic sur un sommet ouvre son panneau (zone, coordonnées, lignes desservantes, degrés entrant/sortant, voisins directs, niveau/rang BFS et distance Dijkstra depuis le départ choisi). La carte Complexité en tête a été remplacée par le compteur d'atteignables (24/31 depuis Analakely).
- **Sélecteurs départ/destination** alimentés par les arrêts réels + bouton « Calculer ».
- **Parcours BFS/DFS** complets (texte intégral, plus de troncature « … »).
- **Itinéraire Dijkstra** : chemin et coût (ex. Analakely → Ivandry : 36 min via la L01).
- **Optimisation gloutonne sur les trajets réels** : tri par début, véhicule affectable
  (disponible/en service) le moins chargé parmi les libres, conflits listés sans arrêter
  le balayage, minutes occupées par véhicule. Sur le seed : 60 trajets, 0 conflit,
  charge répartie sur les 9 véhicules affectables.

## Code

| Fichier | Rôle |
|---|---|
| `model/graph.py` | `Graph` (BFS/DFS/Dijkstra), `build_reference_graph()` (dataset → graphe), `greedy_assignment*` (intervalles et trajets réels) |
| `controllers/graph_controller.py` | lit le repository V1, expose comptages/BFS/DFS/Dijkstra/glouton |
| `app.py` | fenêtre : sidebar YUI V2, KPI, dessin, sélecteurs, parcours, optimisation |

L'ancien `demo_graph()` (8 arêtes codées en dur) est conservé comme exemple autonome
de test, mais **l'application ne l'utilise plus**.

## Limites connues

- Les distances/qualités du dataset sont des estimations documentées par tronçon (pas des relevés terrain ni des temps réels de trafic).
- L'affectation gloutonne n'est pas garantie optimale (critère documenté dans le code et à l'écran).
- Un sommet isolé (aucune ligne) reste visible mais inatteignable : BFS/DFS le signalent par le compte de visités.
