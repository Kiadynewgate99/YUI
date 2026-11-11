# Yui : Urban Transport Analytics & Optimization System

Projet de gestion, d'analyse et d'optimisation d'un réseau de transport urbain.

## Versions

- **V1 Académique** : gestion opérationnelle complète (lignes, arrêts, véhicules,
  trajets, incidents), calculs pandas, anomalies, dashboard et simulation isolée.
- **V2 Algorithmique** : graphe orienté pondéré, BFS, DFS, Dijkstra et affectation gloutonne.
- **V3 Intelligence** : données synthétiques reproductibles, benchmark de modèles
  et comparaison règles / ML.

## Lancer

```bash
cp .env.example .env
docker compose up -d
python3 scripts/init_db.py
python3 scripts/seed_db.py
python3 -m v1.app
```
