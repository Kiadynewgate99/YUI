<div align="center">

# 🚍 Yui — Urban Transport Analytics & Optimization System

**Système d'analyse et d'optimisation d'un réseau de transport urbain**
*Gestion opérationnelle · Algorithmique de graphe · Intelligence prédictive*

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![PyQt6](https://img.shields.io/badge/PyQt6-Interface%20desktop-41CD52?style=flat-square&logo=qt&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-8-persistance-4479A1?style=flat-square&logo=mysql&logoColor=white)
![Licence](https://img.shields.io/badge/Licence-MIT-green?style=flat-square)
![Tests](https://img.shields.io/badge/Tests-68%20fonctions-blue?style=flat-square)
![Historique](https://img.shields.io/badge/Historique-nov.%20%E2%80%93%20d%C3%A9c.%202026-orange?style=flat-square)

Application de bureau développée en **Python** et **PyQt6**, structurée en trois versions progressives
(**V1 Académique → V2 Algorithmique → V3 Intelligence**), adossées à une même base **MySQL**.

[Présentation](#presentation) · [Aperçu](#apercu) · [Fonctionnalités](#fonctionnalites) ·
[Installation](#installation) · [Lancement](#lancement) · [Configuration](#configuration) ·
[Base de données](#base-de-donnees) · [Tests](#tests) · [Documentation](#documentation) ·
[Contribution](#contribution)

</div>

---

<a id="presentation"></a>

## 🚀 Présentation

**Yui** est une application d'aide à l'exploitation d'un réseau de transport urbain
(inspirée des lignes de taxi-be d'Antananarivo). Elle permet à un responsable ou à un
analyste d'exploitation de :

- suivre l'activité du réseau (lignes, arrêts, véhicules, trajets, incidents) ;
- mesurer ponctualité et retards, et **détecter les anomalies** avec des règles explicables ;
- **simuler des perturbations** sans jamais modifier l'historique réel ;
- calculer des **itinéraires optimaux** sur un graphe orienté pondéré (BFS, DFS, Dijkstra) ;
- **prédire les retards** avec des modèles réellement entraînés et évalués sur un jeu de test.

> **Transparence des données** — le jeu de démonstration est fictif et reproductible
> (12 lignes, 24 arrêts, 12 véhicules, 60 trajets, 12 incidents sur 7 jours).
> Les données de la V3 sont **synthétiques, générées avec une graine fixe**, et toujours
> présentées comme telles : aucun chiffre affiché n'est une constante codée en dur.

<a id="apercu"></a>

## 📸 Aperçu

| V1 — Tableau de bord | V2 — Laboratoire réseau |
|:---:|:---:|
| ![Tableau de bord V1](v1/screenshots/v1-dashboard.png) | ![Laboratoire réseau V2](v2/screenshots/v2-route-lab.png) |

| V1 — Analyse des retards | V3 — Studio prédictif |
|:---:|:---:|
| ![Analyse des retards V1](v1/screenshots/v1-analyse-retards.png) | ![Studio prédictif V3](v3/screenshots/v3-predictive-studio.png) |

<details>
<summary><strong>Mode sombre (V1 · V2 · V3)</strong> — cliquez pour afficher</summary>

<br>

| V1 sombre | V2 sombre | V3 sombre |
|:---:|:---:|:---:|
| ![V1 mode sombre](v1/screenshots/v1-dashboard-dark.png) | ![V2 mode sombre](v2/screenshots/v2-route-lab-dark.png) | ![V3 mode sombre](v3/screenshots/v3-predictive-studio-dark.png) |

</details>

<a id="fonctionnalites"></a>

## ✨ Fonctionnalités

### Les trois versions du projet

| Version | Sprints | Thème | Livrable principal |
|:---|:---:|:---|:---|
| **V1 Académique** | S0 – S7 | Gestion opérationnelle | Application complète : référentiel, trajets, incidents, KPI, anomalies, simulation — persistance **MySQL** de référence |
| **V2 Algorithmique** | S8 – S11 | Optimisation réseau | Graphe orienté pondéré (31 arrêts, 39 tronçons), BFS / DFS / Dijkstra, affectation gloutonne des véhicules |
| **V3 Intelligence** | S12 – S14 | Prédiction | Données synthétiques reproductibles (2 400 trajets), 4 modèles entraînés et comparés, détection d'anomalies règles / statistique / Isolation Forest |

### V1 — Gestion et analyse (9 modules)

Le socle métier, conforme au cahier des charges :

1. **Tableau de bord** — KPI, filtres par période et par ligne, graphiques (pandas/Matplotlib) ;
2. **Lignes, Arrêts, Véhicules, Trajets, Incidents** — CRUD complet validé par les règles métier `RG-*` ;
3. **Analyse des retards** — retards par ligne/véhicule, carte « ligne × heure », podium des retards ;
4. **Détection des anomalies** — alertes explicables (retard ponctualité, retard majeur, incident récurrent…) ;
5. **Simulation** — scénarios de perturbation isolés (« véhicule indisponible »), **sans mutation de l'historique**.

### V2 — Algorithmique réseau

- Graphe orienté pondéré construit depuis le dataset de référence (31 arrêts réels d'Antananarivo, 9 lignes, 39 tronçons avec distance et qualité de route) ;
- **BFS** (rangs de visite), **DFS**, **Dijkstra** avec reconstruction du plus court chemin (poids = temps estimé selon la qualité de route) ;
- **Affectation gloutonne** des trajets réels de la V1 aux véhicules disponibles, conflits listés sans interrompre le balayage ;
- Graphe interactif : déplacement, zoom, clic sur un sommet pour le détail, chemin surligné en or.

### V3 — Intelligence prédictive

Modèles **réellement entraînés** sur un split train/test reproductible (80 % / 20 %, graine 42),
features **sans fuite** (la cible « retard » n'entre jamais dans `build_features()`) :

| Modèle | MAE (min) | RMSE (min) | R² | Rôle |
|---|---:|---:|---:|:---|
| Baseline (moyenne du train) | 5,11 | 6,32 | 0,000 | Référence |
| **Linear Regression** | **4,05** | **5,02** | **0,367** | 🏆 Champion |
| Gradient Boosting | 4,19 | 5,18 | 0,326 | Runner-up |
| Random Forest | 4,26 | 5,31 | 0,294 | Comparaison |
| Decision Tree | 5,58 | 6,89 | −0,191 | Comparaison |

Détection d'anomalies comparée sur le même jeu : **règles métier**, **seuil statistique**
et **Isolation Forest** (scikit-learn), avec divergences calculées en différence symétrique.

<a id="architecture"></a>

## 🏗️ Architecture

```mermaid
flowchart LR
    subgraph V1["V1 · Académique (S0–S7)"]
        A["Référentiel : lignes, arrêts,<br/>véhicules, trajets, incidents"]
        B["MySQL · 6 tables<br/>12 / 24 / 12 / 60 / 12"]
        C["KPI · anomalies RG-* · simulation isolée"]
        A --> B --> C
    end
    subgraph V2["V2 · Algorithmique (S8–S11)"]
        D["Graphe orienté pondéré<br/>BFS · DFS · Dijkstra · glouton"]
    end
    subgraph V3["V3 · Intelligence (S12–S14)"]
        E["Synthétique seedée · 4 modèles<br/>MAE / RMSE / R² · Isolation Forest"]
    end
    C --> D --> E
    B -. "mêmes données" .-> D
    B -. "codes lignes/véhicules" .-> E
```

Principes de conception :

- **Séparation stricte des couches** — les vues PyQt ne contiennent ni SQL ni calcul métier :
  règles et statistiques dans `model/`, actions utilisateur dans `controllers/`,
  graphiques dans `analytics/`, accès données dans `db/` et `data/` ;
- **MySQL est la persistance de référence** (requêtes paramétrées) — SQLite et le repository
  mémoire ne servent qu'aux tests rapides ; **aucun repli SQLite silencieux** ;
- **La simulation ne mute jamais l'historique** : hypothèses tracées, données réelles intactes ;
- **Interface claire par défaut**, mode sombre optionnel (`UTAS_THEME=dark`), polices et icônes
  embarquées dans `assets/` (Anton, Bricolage Grotesque, Noto Sans) — aucun asset externe requis.

### Arborescence

```text
UTAS_final/
├── assets/                  # Polices (Anton, Bricolage Grotesque, Noto Sans) et icônes SVG Yui
├── scripts/                 # init_db.py (schéma) · seed_db.py (jeu de démonstration)
├── simulation_seeds/        # Scénarios de perturbation reproductibles (JSON)
├── v1/                      # V1 Académique — app.py, model/, controllers/, views/, analytics/, db/, tests/
├── v2/                      # V2 Algorithmique — graphe, dataset de référence, laboratoire réseau
├── v3/                      # V3 Intelligence — pipeline prédictive, benchmark, anomalies
├── docker-compose.yml       # MySQL 8 local en un commande
├── .env.example             # Modèle de configuration (à copier en .env)
├── CHANGELOG.md             # Historique des versions
└── versions.json            # Découpage des sprints S0–S14
```

<a id="installation"></a>

## 🛠️ Installation

### Prérequis

| Outil | Version conseillée | Rôle |
|:---|:---:|:---|
| Python | ≥ 3.10 | Runtime (syntaxe `X \| None`, dataclasses) |
| MySQL | 8.x | Persistance de référence — ou `docker compose up -d` |
| Dépendances Python | voir `v*/requirements.txt` | PyQt6, pandas, Matplotlib, mysql-connector, pytest (+ scikit-learn pour la V3) |

### Démarrage rapide

```bash
# 1. Cloner le dépôt puis entrer dans le projet
git clone <url-du-depot-distant> UTAS_final
cd UTAS_final

# 2. Environnement virtuel et dépendances
python3 -m venv .venv
source .venv/bin/activate            # Linux/macOS — sous Windows : .venv\Scripts\activate
pip install -r v1/requirements.txt

# 3. Configuration (ne jamais committer le fichier .env)
cp .env.example .env

# 4. Base de données : MySQL local via Docker…
docker compose up -d

# 5. …ou votre serveur MySQL habituel sur le port 3306, puis :
python3 scripts/init_db.py           # crée la base et les 6 tables (idempotent)
python3 scripts/seed_db.py           # jeu de démonstration si la base est vide
```

> ⚠️ **Réinitialisation** — `python3 scripts/seed_db.py --reset` efface les données et demande
> une confirmation explicite. À réserver au développement.

<a id="lancement"></a>

## ▶️ Lancement

Depuis la racine du projet (même base MySQL pour les trois versions) :

```bash
python3 -m v1.app   # V1 Académique — gestion opérationnelle
python3 -m v2.app   # V2 Algorithmique — laboratoire réseau
python3 -m v3.app   # V3 Intelligence — studio prédictif (scikit-learn requis)
```

Options utiles :

```bash
# Thème sombre
UTAS_THEME=dark python3 -m v1.app

# Capture d'écran headless (utile pour les soutenances)
QT_QPA_PLATFORM=offscreen python3 -m v1.app --screenshot v1/screenshots/v1-dashboard.png
```

<a id="configuration"></a>

## ⚙️ Configuration

Tout passe par les variables d'environnement `UTAS_*` (voir [`.env.example`](.env.example)) —
aucune valeur sensible n'est codée en dur.

| Variable | Défaut | Description |
|:---|:---:|:---|
| `UTAS_DB_DRIVER` | `mysql` | Pilote de persistance : `mysql` (référence), `sqlite` ou `demo` (tests/dev uniquement) |
| `UTAS_DB_HOST` / `UTAS_DB_PORT` | `127.0.0.1` / `3306` | Serveur MySQL |
| `UTAS_DB_USER` / `UTAS_DB_PASSWORD` / `UTAS_DB_NAME` | `yui` / — / `utas` | Identifiants et base de données |
| `UTAS_DB_PATH` | `~/.local/share/yui/utas.sqlite3` | Fichier SQLite (pilote `sqlite` uniquement) |
| `UTAS_THEME` | `light` | Thème de l'interface : `light` ou `dark` |
| `UTAS_PUNCTUALITY_THRESHOLD` | `10` | Seuil de ponctualité (minutes) |
| `UTAS_LONG_TRIP_THRESHOLD` | `20` | Seuil « trajet long » (minutes) |
| `UTAS_MAJOR_DELAY_THRESHOLD` | `30` | Seuil « retard majeur » (minutes) |
| `UTAS_RECURRING_INCIDENT_THRESHOLD` | `3` | Seuil « incident récurrent » (occurrences) |

<a id="base-de-donnees"></a>

## 🗄️ Base de données

Le schéma MySQL (`v1/db/schema.sql`) comporte **6 tables** avec clés étrangères et index :

| Table | Contenu |
|:---|:---|
| `Lignes` | Lignes du réseau (code unique, départ, arrivée, statut actif) |
| `Arrets` | Arrêts desservis |
| `Ligne_Arrets` | Affectation ordonnée des arrêts à leurs lignes |
| `Vehicules` | Véhicules (immatriculation unique, type, capacité, statut) |
| `Trajets` | Trajets planifiés/réalisés (chevauchements contrôlés par les règles `RG-*`) |
| `Incidents` | Incidents par trajet (type, gravité, durée, description) |

Jeu de démonstration seedé : **12 lignes, 24 arrêts, 12 véhicules, 60 trajets (7 jours), 12 incidents**,
diversifié volontairement (lignes ponctuelles et chroniquement en retard, tous types de gravité)
pour rendre les analyses et les anomalies lisibles dès le premier lancement.

<a id="tests"></a>

## ✅ Tests

La suite compte **68 fonctions de test** :

| Version | Tests | Couverture principale |
|:---|:---:|:---|
| V1 | 44 | Règles `RG-*`, métriques réelles, pandas, intégration MySQL, UI headless et simulation |
| V2 | 13 | BFS / DFS / Dijkstra, glouton sans chevauchement, dataset de référence, UI |
| V3 | 11 | Génération reproductible, anti-fuite des features, benchmark réel, anomalies, UI |

```bash
# Tous les tests (Qt en mode hors écran, sans affichage)
QT_QPA_PLATFORM=offscreen python3 -m pytest -q

# Par version
QT_QPA_PLATFORM=offscreen python3 -m pytest v1/tests v2/tests v3/tests -q

# Intégration MySQL (base de test dédiée obligatoire, suffixe _test)
UTAS_TEST_MYSQL=1 UTAS_DB_NAME=utas_test python3 -m pytest v1/tests/test_mysql_repository.py -q
```

> Les tests MySQL sont **sautés par défaut** et refusent toute base ne se terminant pas par `_test`.

<a id="documentation"></a>

## 📚 Documentation

Chaque version est livrée avec son README détaillé et sa documentation LaTeX (sources `.tex` ; PDF compilés générés localement, non versionnés) :

| Version | README | Documents |
|:---:|:---|:---|
| V1 | [`v1/README.md`](v1/README.md) | Technique, documentation, explications détaillées, présentation, aléas & solutions (`v1/docs/`) |
| V2 | [`v2/README.md`](v2/README.md) | Présentation, documentation normale, documentation technique |
| V3 | [`v3/README.md`](v3/README.md) | Présentation, documentation normale, documentation technique |

Scénarios de simulation reproductibles : [`simulation_seeds/`](simulation_seeds/README.md)
(`vehicle_unavailable_peak`, `vehicle_unavailable_evening`, `vehicle_unavailable_maintenance`).

### 🕘 Historique du projet

Le projet a été construit de façon incrémentale **du 11 novembre au 11 décembre 2026** (plus de
40 commits), dans l'ordre du cahier des charges : socle V1 (S0–S7), extension algorithmique V2
(S8–S11), puis intelligence prédictive V3 (S12–S14), avec tests et documentation à chaque étape.
Détail des versions : [`CHANGELOG.md`](CHANGELOG.md) · tags `v0.1.0` (V1), `v0.2.0` (V2), `v1.0.0` (V3 finale).

<a id="contribution"></a>

## 🤝 Contribution

1. Créez une branche dédiée : `git checkout -b feat/ma-fonctionnalite` ;
2. Écrivez des commits **en français**, au format *type(scope): description* —
   ex. `feat(v1): ajoute le filtre par ligne sur l'analyse des retards` ;
3. Lancez la suite complète : `QT_QPA_PLATFORM=offscreen python3 -m pytest -q` ;
4. Ouvrez une pull request en décrivant le changement et son impact sur les règles métier.

### 🔒 Sécurité

- **Ne jamais committer** de fichier `.env` ni d'identifiant réel (le dépôt est protégé par `.gitignore`) ;
- toutes les écritures passent par des **requêtes paramétrées** et les validations `RG-*` ;
- la réinitialisation de la base (`--reset`) exige une confirmation et est refusée en production par les tests d'intégration.

### ⚠️ Limites connues

- Données de démonstration **fictives** (V1) et **synthétiques** (V3) : les métriques mesurent la qualité
  sur le générateur, pas sur le trafic réel ;
- distances et qualités de route de la V2 : estimations documentées par tronçon, pas des relevés terrain ;
- l'affectation gloutonne n'est pas garantie optimale (critère explicite dans le code et à l'écran) ;
- sans scikit-learn, la V3 démarre en **mode dégradé explicite** (baseline seule, jamais de chiffres inventés).

<a id="licence"></a>

## 📄 Licence

Distribué sous licence **MIT** — voir [`LICENSE`](LICENSE).

---

<div align="center">

**Yui — Urban Transport Analytics & Optimization System**
*Projet académique · Python · PyQt6 · MySQL · pandas · scikit-learn*

</div>
