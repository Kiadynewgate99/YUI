"""Tests UI V3 : le formulaire de prédiction répond avec le modèle réellement entraîné."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from PyQt6.QtWidgets import QApplication

from v1.model.service import DemoRepository
from v3.app import Window
from v3.controllers.predictive_controller import PredictiveController


@pytest.fixture(scope="module")
def qapp():
    yield QApplication.instance() or QApplication([])


def test_prediction_form_returns_estimate(qapp):
    pytest.importorskip("sklearn")
    w = Window(controller=PredictiveController(repo=DemoRepository(), n=600, seed=42))
    w.show()
    for _ in range(10): qapp.processEvents()
    assert w.controller.champion_model is not None
    assert w.line_combo.count() == 12 and w.vehicle_combo.count() == 12
    w._do_predict()
    assert "Retard prédit" in w._predict_label.text()
    w.close()
