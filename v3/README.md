# V3 : Intelligence prédictive (entraînée, pas déclarée)

Cette version suit S12 à S14 : données synthétiques reproductibles issues des codes
lignes/véhicules V1, features sans fuite, **modèles réellement entraînés** sur un split
train/test, comparaison règles explicites / seuil statistique / Isolation Forest réel.
**Gate V3** : aucun chiffre affiché sans calcul derrière (l'ancien benchmark constant
a été supprimé).

## Lancement

scikit-learn est requis pour l'entraînement. Sur un poste sans accès root aux packages
système, utilisez un environnement virtuel (recommandé) :

```bash
python3 -m venv .venv
.venv/bin/pip install -r v3/requirements.txt
export UTAS_DB_DRIVER=mysql UTAS_DB_HOST=127.0.0.1 UTAS_DB_PORT=3306 UTAS_DB_USER=yui UTAS_DB_PASSWORD=yui_dev UTAS_DB_NAME=utas
.venv/bin/python scripts/init_db.py && .venv/bin/python scripts/seed_db.py
.venv/bin/python -m v3.app
.venv/bin/python -m pytest v3/tests -q
```

Sans scikit-learn, l'application démarre en mode dégradé explicite : baseline seule,
prédiction refusée avec la marche à suivre pour installer les dépendances.

## Données et anti-fuite (S12)

- Génération seedée (`seed=42`, `random.Random` isolé) de 2 400 trajets synthétiques,
  depuis les codes lignes/véhicules relus dans la base V1 (12 lignes, 12 véhicules).
  Source affichée dans l'interface : synthétique tracé, jamais du trafic réel.
- **Features** (sans la cible) : ligne, véhicule, heure, jour de semaine, durée prévue,
  indicateur d'heure de pointe (7h, 8h, 17h, 18h). Le retard (`delay`) est la cible,
  il n'entre jamais dans `build_features()`.
- **Split reproductible** : 80 % train / 20 % test, graine fixe, aucun recouvrement.

## Modèles et métriques (S13)

Quatre régresseurs en pipelines (one-hot ligne/véhicule + scaling) entraînés sur le train
et notés sur le test : Gradient Boosting, Random Forest, Decision Tree, Linear Regression.
MAE, RMSE et R² sont **calculés** (test unitaire : le champion doit battre la baseline).

Exemple de sortie réelle (seed 42, n=2400) :

| Modèle | MAE | RMSE | R² | Rôle |
|---|---:|---:|---:|---|
| Baseline (moyenne du train) | 5,11 | 6,32 | 0,000 | Référence |
| Linear Regression | **4,05** | 5,02 | 0,367 | Champion |
| Gradient Boosting | 4,19 | 5,18 | 0,326 | Runner-up |
| Random Forest | 4,26 | 5,31 | 0,294 | Baseline |
| Decision Tree | 5,58 | 6,89 | -0,191 | Baseline |

Le champion est le modèle de MAE minimale sur le test (ici la régression linéaire,
cohérent avec un générateur essentiellement linéaire). La prédiction en direct utilise
ce pipeline champion entraîné.

## Anomalies (S14)

Trois familles comparées sur le même jeu synthétique :

- **Règles métier** : retard > 30 min (cohérent RG-ANO-02).
- **Seuil statistique** : |retard − moyenne globale| > 18 min (moyenne précalculée, O(n)).
- **Isolation Forest réel** (scikit-learn, entraîné sur les features, contamination 2 %).
- Divergences = différence **symétrique** des ensembles règles/seuil (pas |a| − |b|).

## Code

| Fichier | Rôle |
|---|---|
| `model/predictive.py` | génération, split, features, entraînement, métriques, anomalies, prédiction |
| `controllers/predictive_controller.py` | codes V1, entraînement au démarrage, résumé pour l'IHM, repli sans sklearn |
| `app.py` | fenêtre : KPI réels, benchmark + graphique MAE, formulaire de prédiction, anomalies, traçabilité |

## Limites connues

- Données synthétiques : les métriques mesurent la qualité sur ce générateur, pas sur le trafic réel.
- Split aléatoire seedé (pas temporel) : adapté à un jeu généré sans dates ; un split temporel serait préférable sur données réelles.
- Sans scikit-learn : mode dégradé baseline seule (assumé et signalé, jamais de constantes déguisées).
