"""Tests UI : la simulation doit fonctionner au clic réel sur le bouton du dialog.

Répertorie le bug historique : le bouton « Apply » n'émet pas `accepted()`,
donc SimulationDialog ne validait jamais. Le dialog utilise désormais Save.
Exécution headless : QT_QPA_PLATFORM=offscreen est forcé avant toute fenêtre.
"""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg  # noqa: E402
from PyQt6.QtCore import QPoint, Qt, QTimer  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import (  # noqa: E402
    QApplication, QDialog, QFileDialog, QLabel, QMessageBox, QPushButton,
)

from v1.analytics.charts import (  # noqa: E402
    canvas_delay_by_line, canvas_for_dashboard, canvas_podium_lines,
)
from v1.app import MainWindow  # noqa: E402
from v1.controllers.app_controller import AppController  # noqa: E402
from v1.model.service import DemoRepository  # noqa: E402


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


def _window():
    return MainWindow(controller=AppController(repo=DemoRepository()))


def _label_texts(window):
    return [label.text() for label in window.findChildren(QLabel)]


def test_sidebar_options_have_yui_svg_icons(qapp):
    window = _window()
    assert len(window.buttons) == 9
    for button in window.buttons:
        assert not button.icon().isNull()
        assert "◈" not in button.text()
        assert "○" not in button.text()
    window.close()


def test_simulation_dialog_save_button_runs_simulation(qapp):
    window = _window()
    window.show()
    window.show_module(8)
    assert window._sim_result is None

    def auto_click():
        for dlg in qapp.topLevelWidgets():
            if isinstance(dlg, QDialog) and dlg.windowTitle() == "Lancer une perturbation":
                idx = dlg.vehicle.findData(4)  # VH-204 : trajet 15 le 24/11 à 07:50.
                dlg.vehicle.setCurrentIndex(idx)
                for button in dlg.findChildren(QPushButton):
                    if button.text().lower().startswith("save"):
                        button.click()
                        return
                raise AssertionError("Bouton Save introuvable dans SimulationDialog")

    QTimer.singleShot(300, auto_click)
    QTimer.singleShot(100, window.launch_simulation)
    # Laisse le temps au dialog de se fermer et à la page de se reconstruire.
    QTest.qWait(1500)
    assert window._sim_result is not None, "La simulation n'a rien produit au clic sur Save"
    assert window._sim_result["vehicle_id"] == 4
    assert 15 in window._sim_result["impacted_trip_ids"]  # VH-204, 24/11, trajet 07:50-08:16.
    window.close()


def test_analysis_bar_click_drills_down_to_trips(qapp):
    """Clic sur une barre du graphique des lignes -> page Trajets filtrée sur la ligne."""
    window = _window()
    window.resize(1180, 900)
    window.show()
    window.show_module(6)
    for _ in range(10):
        qapp.processEvents()

    target = None
    for canvas in window.findChildren(FigureCanvasQTAgg):
        if not canvas.figure.axes:
            continue
        if any(getattr(c, "gid", "") for c in canvas.figure.axes[0].containers):
            target = canvas
            break
    assert target is not None, "Graphique des lignes introuvable"

    ax = target.figure.axes[0]
    # Transformée display (origine bas-gauche) : milieu de la barre de la
    # dernière catégorie triée (index 11 = retard maximal, L05).
    disp = ax.transData.transform((8, 11))
    # Coordonnées display Matplotlib (origine bas-gauche) -> widget Qt (origine haut-gauche).
    QTest.mouseClick(
        target, Qt.MouseButton.LeftButton,
        pos=QPoint(int(disp[0]), int(target.height() - disp[1])),
    )
    for _ in range(10):
        qapp.processEvents()
    assert window.current_idx == 4, "Le clic barre n'a pas ouvert la page Trajets"
    assert window._filter_line_id == 5  # L05 : retard moyen maximal du seed étendu.
    window.close()


def test_no_sidebar_footer_no_source_bubble_and_insight_categories(qapp):
    window = _window()
    all_labels = _label_texts(window)
    assert not any(
        t.startswith("DONNÉES MYSQL") for t in all_labels
    ), "Pied de sidebar encore présent"
    assert not any(
        t.strip() == "MySQL · Yui V1" for t in all_labels
    ), "Bulle source encore présente"

    window.show_module(6)
    for _ in range(10):
        qapp.processEvents()
    joined = " | ".join(_label_texts(window)).upper()
    assert "TOP 3 : LIGNES LES PLUS EN RETARD" in joined
    assert "TOP 3 : VÉHICULES LES PLUS EN RETARD" in joined
    assert "TOP 3 : TRAJETS LES PLUS TARDIFS" in joined
    window.close()


def test_brand_is_yui_not_utas(qapp):
    window = _window()
    texts = _label_texts(window)
    assert any(t.startswith("YUI") for t in texts)
    assert not any(t.startswith("UTAS") for t in texts)
    window.close()


def test_export_analysis_csv_writes_real_file(qapp, tmp_path, monkeypatch):
    window = _window()
    window.show_module(6)
    target = tmp_path / "analyse.csv"
    monkeypatch.setattr(
        QFileDialog, "getSaveFileName",
        staticmethod(lambda *args, **kwargs: (str(target), "CSV (*.csv)")),
    )
    monkeypatch.setattr(
        QMessageBox, "information", staticmethod(lambda *args, **kwargs: None)
    )
    data = window.controller.analysis(
        window._filter_start, window._filter_end, window._filter_line_id
    )
    window._export_analysis_csv(data)
    lines = target.read_text().splitlines()
    assert lines[0].startswith("trip_id,")
    assert len(lines) == 61  # En-tête + 60 trajets du seed étendu.
    window.close()


def test_podium_canvas_builds(qapp):
    canvas = canvas_podium_lines({"L01": 11.0, "L02": 17.3, "L04": 17.7})
    assert canvas is not None
    assert len(canvas.figure.axes) == 1

    window = _window()
    window.show_module(6)
    for _ in range(10):
        qapp.processEvents()
    texts = " ".join(_label_texts(window)).upper()
    assert "PODIUM DES RETARDS" in texts
    window.close()


def test_charts_adapt_to_many_categories(qapp):
    small = canvas_delay_by_line({"L01": 5.0})
    big = canvas_delay_by_line(
        {f"L{i:02d}": float(i) for i in range(1, 25)}
    )
    assert big.figure.get_size_inches()[1] > small.figure.get_size_inches()[1]

    repo = DemoRepository()
    dashboard_canvas = canvas_for_dashboard(repo, repo.trips)
    # Couleurs cyclées : aucune barre perdue.
    assert len(dashboard_canvas.figure.axes[0].patches) == len(repo.lines)


def test_window_resize_relayouts_without_error(qapp):
    window = _window()
    window.resize(980, 640)
    window.show()
    window.show_module(6)
    for _ in range(10):
        qapp.processEvents()
    window.resize(1600, 1000)
    for _ in range(10):
        qapp.processEvents()
    if hasattr(window, "_resize_timer"):
        window._resize_timer.timeout.emit()
    window.show_module(6)
    for _ in range(10):
        qapp.processEvents()
    window.close()
