# Historique des versions

Toutes les modifications notables de **Yui — Urban Transport Analytics & Optimization System**
sont consignées dans ce fichier, en français.

Le format s'inspire de [Keep a Changelog](https://keepachangelog.com/fr/1.0.0/) :
**Ajouts**, **Modifications**, **Corrections**, **Tests** et **Documentation**.

Le projet progresse par versions successives, chacune adossée à la précédente :

- **V1 Académique** (sprints S0–S7) → base de gestion opérationnelle ;
- **V2 Algorithmique** (sprints S8–S11) → graphe et optimisation ;
- **V3 Intelligence** (sprints S12–S14) → données synthétiques, modèles entraînés, anomalies ML.

---

## [Non publié]

### Retrait

- Retrait des 11 PDF compilés du dépôt distant (sources LaTeX `.tex` conservées) ;
  motif `*.pdf` ajouté au `.gitignore` pour ne pas les reversionner.

---

## [1.0.0] — 2026-12-11 · V3 Intelligence (finale)

### Ajouts

- Pipeline prédictive complète : génération synthétique reproductible de 2 400 trajets
  (graine 42, codes lignes/véhicules relus en base V1), features sans fuite
  (la cible « retard » exclue de `build_features()`), split train/test 80/20 ;
- Quatre régresseurs réellement entraînés en pipelines scikit-learn
  (Linear Regression, Gradient Boosting, Random Forest, Decision Tree),
  comparés à une baseline par MAE, RMSE et R² calculés sur le jeu de test ;
- Détection d'anomalies en trois familles comparées sur le même jeu :
  règles métier, seuil statistique et Isolation Forest réel (contamination 2 %) ;
- Studio prédictif V3 : KPI réels, benchmark graphique, formulaire de prédiction
  sur le modèle champion, divergences en différence symétrique des ensembles ;
- Mode dégradé explicite si scikit-learn est absent (baseline seule, jamais de constantes).

### Tests

- Génération reproductible, tailles du dataset, split sans recouvrement,
  exclusion de la cible des features, benchmark réel battant la baseline,
  prédiction finie, symétrie des divergences, formulaire de prédiction de l'IHM.

### Documentation

- Présentation, documentation normale et documentation technique V3 (LaTeX).

---

## [0.2.0] — 2026-12-08 · V2 Algorithmique

### Ajouts

- Graphe orienté pondéré du réseau : 31 arrêts réels d'Antananarivo, 9 lignes,
  39 tronçons avec distance (km) et qualité de route converties en temps de parcours ;
- Algorithmes BFS (rangs de visite), DFS et Dijkstra avec reconstruction du chemin ;
- Affectation gloutonne des trajets réels de la V1 aux véhicules affectables,
  conflits listés sans arrêter le balayage et minutes occupées par véhicule ;
- Laboratoire réseau interactif : dessin du graphe géoréférencé (déplacer, zoomer,
  recentrer), clic sur un sommet pour son détail, plus court chemin surligné en or
  avec flèches directionnelles ;
- KPI réels lus dans le graphe construit (compteur d'atteignables depuis le départ choisi).

### Tests

- BFS/DFS/Dijkstra sur graphes unitaires, cas inatteignable, conflits du glouton,
  graphe construit depuis le repository V1, intégrité et poids du dataset de référence,
  interactions de l'IHM (clic nœud, panoramique, recentrage).

### Documentation

- Présentation, documentation normale et documentation technique V2 (LaTeX).

---

## [0.1.0] — 2026-11-27 · V1 Académique

### Ajouts

- Socle métier complet : entités ligne, arrêt, véhicule, trajet et incident,
  règles métier `RG-*` (unicité des codes, chevauchements, horaires réels,
  statuts autorisés) et messages explicites ;
- Persistance **MySQL de référence** (6 tables `Lignes`, `Arrets`, `Ligne_Arrets`,
  `Vehicules`, `Trajets`, `Incidents`, requêtes paramétrées, transactions) —
  SQLite et repository mémoire réservés aux tests, sans repli silencieux ;
- Jeu de démonstration reproductible : 12 lignes, 24 arrêts, 12 véhicules,
  60 trajets sur 7 jours et 12 incidents ;
- Interface PyQt6 en 9 modules : tableau de bord, référentiels, analyse des retards
  (pandas, carte ligne × heure), détection d'anomalies explicables et simulation
  de perturbations isolée de l'historique réel ;
- Thèmes clair/sombre, écran de démarrage non bloquant, polices et icônes embarquées
  (`assets/`), infrastructure locale `docker-compose.yml` (MySQL 8) et scripts
  `init_db.py` / `seed_db.py` idempotents ;
- Scénarios de simulation reproductibles en JSON (`simulation_seeds/`).

### Tests

- Règles métier et métriques sur repository mémoire (25 tests),
  intégration MySQL protégée par la base `_test` (10 tests),
  interface headless, exports CSV et non-mutation de l'historique par la simulation.

### Documentation

- Documentation technique, documentation V1, explications détaillées,
  présentation du projet et aléas/solutions (LaTeX), README par version.

---

## Notes de version

- Les tags Git `v0.1.0`, `v0.2.0` et `v1.0.0` marquent respectivement la fin des
  versions V1, V2 et V3 du projet.
- Historique de construction : du 11 novembre au 11 décembre 2026, dans l'ordre
  du cahier des charges (S0 → S14).
