# Yui V1 — Gestion opérationnelle du réseau de transport urbain

Application PyQt6 : référentiel (lignes, arrêts, véhicules), trajets,
incidents, indicateurs, détection d'anomalies et simulation de perturbations.
Persistance MySQL (référence du cahier des charges), SQLite jetable pour
les tests uniquement.

## Lancer

Depuis le dossier parent (`UTAS_final/`) :

```bash
python3 -m pip install -r v1/requirements.txt
python3 scripts/init_db.py     # crée la base et les 6 tables (idempotent)
python3 scripts/seed_db.py     # jeu de démonstration si la base est vide
python3 -m v1.app
```

La configuration se fait par variables `UTAS_*` (voir `.env.example` à la
racine du projet) : `UTAS_DB_HOST/PORT/USER/PASSWORD/NAME`,
`UTAS_DB_DRIVER=mysql|sqlite|demo` et les seuils métier.

Capture d'écran (utile pour les soutenances) :

```bash
QT_QPA_PLATFORM=offscreen python3 -m v1.app --screenshot v1/screenshots/v1-dashboard.png
```

## Tester

```bash
QT_QPA_PLATFORM=offscreen python3 -m pytest v1/tests -q
```

Les tests MySQL (`test_mysql_repository.py`) sont sautés sauf si
`UTAS_TEST_MYSQL=1` avec une base se terminant par `_test`.

## Structure

```text
v1/
├── app.py                  # point d'entrée : splash, puis fenêtre principale
├── config.py               # configuration par environnement (DB + seuils)
├── db/
│   ├── connection.py       # connexions MySQL/SQLite, curseur transactionnel
│   └── schema.sql          # DDL MySQL : 6 tables + index
├── controllers/
│   └── app_controller.py   # orchestration vue <-> modèle, choix du repository
├── model/
│   ├── entities.py         # dataclasses Line/Vehicle/Trip/Incident, constantes
│   ├── demo_repository.py  # règles métier (RG-*), indicateurs, repository mémoire
│   ├── mysql_repository.py # persistance MySQL : validation, transaction, rechargement
│   ├── sqlite_repository.py# persistance SQLite (tests/dev)
│   └── service.py          # ré-exporte les modules ci-dessus (compatibilité)
├── data/
│   └── seed.py             # jeu de démonstration partagé mémoire/MySQL
├── analytics/
│   ├── charts.py           # graphiques Matplotlib habillés au thème
│   └── pandas_analysis.py  # agrégats pandas (groupby, heatmap pivot_table)
├── views/
│   ├── main_window.py      # fenêtre principale : 9 pages, filtres, actions
│   ├── forms.py            # 7 boîtes de dialogue de saisie validées
│   ├── theme.py            # palettes clair/sombre, QSS, polices
│   ├── splash.py           # écran de démarrage non bloquant
│   └── status_style.py     # libellés des statuts
├── tests/                  # unitaires (mémoire), UI headless, intégration MySQL
├── docs/                   # documentation LaTeX (sources .tex ; PDF non versionnés)
└── screenshots/            # captures d'écran
```

Les anciens chemins `v1.connection`, `v1.model.service` et
`v1.app.MainWindow` restent valides : ce sont des écrans de compatibilité
vers les nouveaux modules.
