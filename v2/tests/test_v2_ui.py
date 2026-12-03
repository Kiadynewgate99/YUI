"""Tests UI V2 : clic sur un sommet (details), pan/zoom, absence de la carte Complexite."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QLabel

from v1.model.service import DemoRepository
from v2.app import Window
from v2.controllers.graph_controller import GraphController


@pytest.fixture(scope="module")
def qapp():
    yield QApplication.instance() or QApplication([])


def _window():
    return Window(controller=GraphController(repo=DemoRepository()))


def test_no_complexity_card(qapp):
    w = _window()
    texts = [lb.text() for lb in w.findChildren(QLabel)]
    assert not any(t.strip().upper().startswith("COMPLEXITÉ") for t in texts)
    assert any(t.strip().startswith("Atteignables".upper()) or "ATTEIGNABLES" in t.upper() for t in texts)
    w.close()


def test_click_node_shows_details(qapp):
    w = _window(); w.resize(1180, 900); w.show()
    for _ in range(10): qapp.processEvents()
    pos = w.canvas.node_widget_pos("Ivandry")
    assert pos is not None
    QTest.mouseClick(w.canvas, Qt.MouseButton.LeftButton, pos=QPoint(int(pos.x()), int(pos.y())))
    for _ in range(10): qapp.processEvents()
    assert w._selected_node == "Ivandry"
    assert w._node_title.text() == "Ivandry"
    assert w._node_labels["zone"].text() == "Nord"
    assert "ANA-IVY" in w._node_labels["lines"].text()
    w.close()


def test_pan_and_reset_view(qapp):
    w = _window(); w.resize(1180, 900); w.show()
    for _ in range(10): qapp.processEvents()
    center = w.canvas.rect().center()
    QTest.mousePress(w.canvas, Qt.MouseButton.LeftButton, pos=center)
    QTest.mouseMove(w.canvas, center + QPoint(45, 30))
    QTest.mouseRelease(w.canvas, Qt.MouseButton.LeftButton, pos=center + QPoint(45, 30))
    for _ in range(10): qapp.processEvents()
    assert w.canvas.offset.x() != 0 or w.canvas.offset.y() != 0
    w.canvas.reset_view()
    assert w.canvas.scale == 1.0 and w.canvas.offset.x() == 0 and w.canvas.offset.y() == 0
    w.close()
