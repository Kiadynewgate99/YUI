"""Contrôleur V3 : données synthétiques tracées, entraînement réel, prédiction.

Source des codes lignes/véhicules : le repository V1 (MySQL par défaut, ou Demo injecté).
Les trajets d'entraînement sont générés (seed fixe) à partir de ces codes : ils sont
présentés comme synthétiques partout dans l'interface, jamais comme du trafic réel.
"""
from v1.controllers.app_controller import AppController
from v1.model.service import DemoRepository
from v3.model.predictive import (
    baseline,
    compare_anomalies,
    generate_dataset,
    predict_delay,
    train_benchmark,
)


class PredictiveController:
    def __init__(self, repo=None, n=2400, seed=42):
        self.repo = repo if repo is not None else AppController().repo
        self.seed = seed
        self.n = n
        lines = sorted(line.code for line in self.repo.lines) or None
        vehicles = sorted(v.registration for v in self.repo.vehicles) or None
        self.lines = lines or [f"L{i:02d}" for i in range(1, 13)]
        self.vehicles = vehicles or [f"VH-{200 + i}" for i in range(1, 13)]
        self.rows = generate_dataset(n=n, seed=seed, lines=self.lines, vehicles=self.vehicles)
        self.error = None
        try:
            trained = train_benchmark(self.rows, seed=seed)
            self.results = trained["results"]
            self.champion = trained["champion"]
            self.champion_model = trained["champion_model"]
            self.baseline_mae = trained["baseline_mae"]
            self.train_size = trained["train_size"]
            self.test_size = trained["test_size"]
        except RuntimeError as exc:  # scikit-learn absent : repli baseline explicite
            self.error = str(exc)
            self.results = [{
                "name": "Baseline (moyenne)", "mae": baseline(self.rows),
                "rmse": 0, "r2": 0, "role": "Référence",
            }]
            self.champion = "—"
            self.champion_model = None
            self.baseline_mae = self.results[0]["mae"]
            self.train_size = n
            self.test_size = 0
        self.compare = compare_anomalies(self.rows)

    def summary(self):
        champion_row = next((r for r in self.results if r["role"] == "Champion"), None)
        return {
            "n": self.n,
            "seed": self.seed,
            "lines": len(self.lines),
            "vehicles": len(self.vehicles),
            "train_size": self.train_size,
            "test_size": self.test_size,
            "baseline_mae": self.baseline_mae,
            "champion": self.champion,
            "champion_mae": champion_row["mae"] if champion_row else None,
            "compare": self.compare,
            "error": self.error,
        }

    def predict(self, line, vehicle, hour, weekday, duration):
        if self.champion_model is None:
            raise RuntimeError(self.error or "Aucun modèle entraîné (scikit-learn manquant).")
        return predict_delay(self.champion_model, line, vehicle, hour, weekday, duration)
