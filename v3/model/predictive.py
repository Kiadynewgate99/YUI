"""V3 — Pipeline prédictive sur données synthétiques tracées (gate V3).

Principe d'honnêteté (S12-S14) :
- les données sont SYNTHÉTIQUES (génération seedée), jamais présentées comme du trafic réel ;
- la cible (delay) n'entre JAMAIS dans les features (anti-fuite) ;
- les modèles sont réellement entraînés sur un train split, évalués sur le test ;
- le benchmark ne contient aucune constante : changer les données change les métriques.
"""
import math
import random
import statistics
from dataclasses import dataclass

DEFAULT_LINES = [f"L{i:02d}" for i in range(1, 13)]
DEFAULT_VEHICLES = [f"VH-{200 + i}" for i in range(1, 13)]
FEATURE_COLUMNS = ["line", "vehicle", "hour", "weekday", "duration", "is_peak"]


@dataclass
class SyntheticTrip:
    line: str
    vehicle: str
    hour: int
    weekday: int
    duration: float
    delay: float


def generate_dataset(n=2400, seed=42, lines=None, vehicles=None):
    """Génère n trajets synthétiques reproductibles (Random isolé, seed fixe = même dataset)."""
    lines = list(lines or DEFAULT_LINES)
    vehicles = list(vehicles or DEFAULT_VEHICLES)
    rng = random.Random(seed)
    rows = []
    for _ in range(n):
        hour = rng.choice(list(range(6, 10)) + list(range(10, 16)) + list(range(16, 20)))
        peak = 8 if hour in (7, 8, 17, 18) else 0
        duration = max(8, rng.gauss(28 + peak, 4))
        delay = max(-4, rng.gauss(peak * .8 + duration * .18, 5))
        rows.append(SyntheticTrip(rng.choice(lines), rng.choice(vehicles), hour,
                                  rng.randint(0, 6), round(duration, 2), round(delay, 2)))
    return rows


def mae(y, p):
    return round(sum(abs(a - b) for a, b in zip(y, p)) / len(y), 2) if y else 0


def rmse(y, p):
    return round(math.sqrt(sum((a - b) ** 2 for a, b in zip(y, p)) / len(y)), 2) if y else 0


def r2_score(y, p):
    if not y:
        return 0
    mean_y = statistics.mean(y)
    ss_tot = sum((a - mean_y) ** 2 for a in y)
    ss_res = sum((a - b) ** 2 for a, b in zip(y, p))
    return round(1 - ss_res / ss_tot, 3) if ss_tot else 0


def baseline(rows):
    """MAE de la prédiction constante = moyenne des retards (sur le jeu fourni)."""
    if not rows:
        return 0
    avg = statistics.mean(r.delay for r in rows)
    return mae([r.delay for r in rows], [avg] * len(rows))


def split_dataset(rows, test_ratio=0.2, seed=42):
    """Split reproductible train/test (copie mélangée seedée, aucun recouvrement)."""
    shuffled = list(rows)
    random.Random(seed).shuffle(shuffled)
    cut = max(1, int(len(shuffled) * (1 - test_ratio)))
    return shuffled[:cut], shuffled[cut:] or shuffled[:1]


def build_features(rows):
    """DataFrame de features SANS la cible delay (anti-fuite S12).

    Colonnes : line, vehicle (catégorielles), hour, weekday, duration, is_peak.
    """
    import pandas as pd

    return pd.DataFrame([
        {
            "line": r.line,
            "vehicle": r.vehicle,
            "hour": r.hour,
            "weekday": r.weekday,
            "duration": r.duration,
            "is_peak": 1 if r.hour in (7, 8, 17, 18) else 0,
        }
        for r in rows
    ], columns=FEATURE_COLUMNS)


def _make_models():
    from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
    from sklearn.linear_model import LinearRegression
    from sklearn.tree import DecisionTreeRegressor

    return [
        ("Gradient Boosting", GradientBoostingRegressor(random_state=42, n_estimators=150, max_depth=3)),
        ("Random Forest", RandomForestRegressor(random_state=42, n_estimators=120, n_jobs=-1)),
        ("Decision Tree", DecisionTreeRegressor(random_state=42)),
        ("Linear Regression", LinearRegression()),
    ]


def _preprocessor(scale=True):
    from sklearn.compose import ColumnTransformer
    from sklearn.preprocessing import OneHotEncoder, StandardScaler

    numeric = StandardScaler() if scale else "passthrough"
    return ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), ["line", "vehicle"]),
        ("num", numeric, ["hour", "weekday", "duration", "is_peak"]),
    ])


def _pipeline(regressor):
    from sklearn.pipeline import Pipeline

    return Pipeline([("prep", _preprocessor()), ("reg", regressor)])


def train_benchmark(rows, seed=42, test_ratio=0.2):
    """Entraîne les 4 modèles sur le train, évalue MAE/RMSE/R² sur le test.

    Retourne un dict : results (liste triée par MAE, rôle Champion/Runner-up/Baseline),
    champion (nom), champion_model (pipeline entraîné, utilisable pour prédire),
    baseline_mae (moyenne du train prédite sur le test), train/test tailles, seed.
    Lève RuntimeError explicite si scikit-learn n'est pas installé.
    """
    try:
        import sklearn  # noqa: F401
    except ImportError as exc:
        raise RuntimeError(
            "scikit-learn n'est pas installé : python3 -m venv .venv puis "
            ".venv/bin/pip install -r v3/requirements.txt (voir v3/README.md)"
        ) from exc
    train, test = split_dataset(rows, test_ratio=test_ratio, seed=seed)
    x_train, y_train = build_features(train), [r.delay for r in train]
    x_test, y_test = build_features(test), [r.delay for r in test]
    train_mean = statistics.mean(y_train)
    base_pred = [train_mean] * len(y_test)
    results = [{
        "name": "Baseline (moyenne du train)", "mae": mae(y_test, base_pred),
        "rmse": rmse(y_test, base_pred), "r2": r2_score(y_test, base_pred), "role": "Référence",
    }]
    champion_model, champion_name, best_mae = None, None, None
    for name, regressor in _make_models():
        model = _pipeline(regressor)
        model.fit(x_train, y_train)
        pred = [float(v) for v in model.predict(x_test)]
        score = mae(y_test, pred)
        results.append({
            "name": name, "mae": score, "rmse": rmse(y_test, pred),
            "r2": r2_score(y_test, pred), "role": "Modèle",
        })
        if best_mae is None or score < best_mae:
            best_mae, champion_name, champion_model = score, name, model
    ranked = sorted([r for r in results if r["role"] == "Modèle"], key=lambda r: r["mae"])
    for i, row in enumerate(ranked):
        row["role"] = "Champion" if i == 0 else ("Runner-up" if i == 1 else "Baseline")
    return {
        "results": results,
        "champion": champion_name,
        "champion_model": champion_model,
        "baseline_mae": results[0]["mae"],
        "train_size": len(train),
        "test_size": len(test),
        "seed": seed,
    }


def benchmark(rows, seed=42):
    """Compatibilité ascendante : [(nom, MAE, R², rôle), ...] réellement calculés sur un split."""
    trained = train_benchmark(rows, seed=seed)
    return [(r["name"], r["mae"], r["r2"], r["role"]) for r in trained["results"]]


def predict_delay(model, line, vehicle, hour, weekday, duration):
    """Prédit le retard (minutes) d'un trajet décrit par ses features (sans la cible)."""
    import pandas as pd

    frame = pd.DataFrame([{
        "line": line, "vehicle": vehicle, "hour": int(hour), "weekday": int(weekday),
        "duration": float(duration), "is_peak": 1 if int(hour) in (7, 8, 17, 18) else 0,
    }], columns=FEATURE_COLUMNS)
    return round(float(model.predict(frame)[0]), 2)


def compare_anomalies(rows):
    """Règles métier vs seuil statistique vs Isolation Forest (modèle réel entraîné).

    - rules : retard > 30 min (cohérent avec RG-ANO-02 de la V1)
    - ml (seuil statistique) : |retard - moyenne globale| > 18 min (moyenne précalculée, O(n))
    - isolation_forest : IsolationForest(sklearn) entraîné sur les features (sans la cible)
    - divergences : taille de la DIFFÉRENCE SYMÉTRIQUE rules Δ ml (pas |a|-|b|)
    """
    if not rows:
        return {"rules": 0, "ml": 0, "isolation_forest": 0, "divergences": 0}
    mean_delay = statistics.mean(r.delay for r in rows)
    rule_idx = {i for i, r in enumerate(rows) if r.delay > 30}
    ml_idx = {i for i, r in enumerate(rows) if abs(r.delay - mean_delay) > 18}
    result = {
        "rules": len(rule_idx),
        "ml": len(ml_idx),
        "divergences": len(rule_idx ^ ml_idx),
        "isolation_forest": 0,
    }
    try:
        from sklearn.ensemble import IsolationForest
        from sklearn.pipeline import Pipeline

        forest = Pipeline([
            ("prep", _preprocessor(scale=False)),
            ("iso", IsolationForest(contamination=0.02, random_state=42)),
        ])
        X = build_features(rows)
        forest.fit(X)
        preds = forest.predict(X)
        result["isolation_forest"] = int(sum(1 for p in preds if p == -1))
    except ImportError:
        result["isolation_forest"] = 0
    return result
