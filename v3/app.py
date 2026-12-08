"""Yui V3 : studio prédictif branché sur les codes V1, modèles réellement entraînés.

Aucun chiffre codé en dur : MAE/RMSE/R² viennent de train_benchmark() (split train/test),
la prédiction vient du pipeline champion entraîné. Données synthétiques tracées (seed).
"""
import os
import sys
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QApplication, QComboBox, QFrame, QGridLayout, QGraphicsOpacityEffect, QHBoxLayout,
    QLabel, QMainWindow, QMessageBox, QPushButton, QScrollArea, QSpinBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QVBoxLayout, QWidget,
)

from .controllers.predictive_controller import PredictiveController
from .views.theme import COLORS, THEMES, qss_for
from .views.splash import SplashScreen

NAV = ["Vue d'ensemble", "Benchmark", "Prédiction", "Anomalies", "Données"]
NAV_ICONS = ["yui-dashboard.svg", "yui-analytics.svg", "yui-trips.svg", "yui-alert.svg", "yui-lines.svg"]


def icon_file(name):
    return str(Path(__file__).resolve().parents[1] / "assets" / "icons" / name)


def lab(text, style=""):
    widget = QLabel(text)
    widget.setStyleSheet(style)
    widget.setWordWrap(True)
    return widget


def mae_chart(results):
    """Barres horizontales des MAE (baseline comprise) pour la section Benchmark."""
    from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
    from matplotlib.figure import Figure

    models = sorted(results, key=lambda r: r["mae"])
    fig = Figure(figsize=(6.2, max(2.0, 0.42 * len(models) + 0.9)), facecolor=COLORS["surface"])
    ax = fig.add_subplot(111)
    ax.set_facecolor(COLORS["surface"])
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(COLORS["border"])
    colors = [COLORS["primary"] if r["role"] == "Champion" else COLORS["secondary"] for r in models]
    ax.barh([r["name"] for r in models], [r["mae"] for r in models], color=colors, height=0.55)
    for i, r in enumerate(models):
        ax.text(r["mae"] + 0.08, i, f"{r['mae']:.2f}".replace(".", ","), va="center",
                fontsize=9, fontweight="bold", color=COLORS["text"])
    ax.set_xlim(0, max((r["mae"] for r in models), default=1) * 1.22)
    ax.invert_yaxis()
    ax.set_xlabel("MAE sur le jeu de test (minutes)", fontsize=8, color=COLORS["muted"])
    ax.grid(axis="x", color=COLORS["grid"], linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors=COLORS["muted"], labelsize=9, length=0)
    fig.subplots_adjust(left=0.34, right=0.97, bottom=0.16, top=0.96)
    canvas = FigureCanvas(fig)
    canvas.setMinimumHeight(min(420, max(180, int(fig.get_size_inches()[1] * 92))))
    return canvas


class Window(QMainWindow):
    def __init__(self, controller=None):
        super().__init__()
        self.controller = controller or PredictiveController()
        self.theme_mode = os.environ.get("UTAS_THEME", "light")
        COLORS.clear(); COLORS.update(THEMES[self.theme_mode])
        self.setWindowTitle("Yui V3 : Predictive Studio")
        self.resize(1180, 800)
        self.setMinimumSize(980, 640)
        self.setStyleSheet(qss_for(self.theme_mode))
        self._sections = {}
        self.build()

    def build(self):
        root = QWidget(); self.setCentralWidget(root)
        outer = QHBoxLayout(root); outer.setContentsMargins(0, 0, 0, 0); outer.setSpacing(0)
        side = QFrame(); side.setObjectName("sidebar"); side.setFixedWidth(240)
        sl = QVBoxLayout(side); sl.setContentsMargins(22, 24, 16, 20); sl.setSpacing(5)
        brand = QLabel("YUI V3\nPREDICTIVE STUDIO")
        brand.setStyleSheet("background:transparent;color:#F1F5F9;font-size:15px;font-weight:800;padding-bottom:22px;")
        sl.addWidget(brand)
        tag = QLabel("INTELLIGENCE PRÉDICTIVE")
        tag.setStyleSheet("color:#94A3B8;font-size:10px;font-weight:700;letter-spacing:1px;")
        sl.addWidget(tag); sl.addSpacing(8)
        self.buttons = []
        for i, label in enumerate(NAV):
            b = QPushButton(label)
            b.setIcon(QIcon(icon_file(NAV_ICONS[i]))); b.setIconSize(b.sizeHint())
            b.setObjectName("active" if i == 0 else "nav")
            b.clicked.connect(lambda _, idx=i: self._go_section(idx))
            self.buttons.append(b); sl.addWidget(b)
        sl.addStretch()
        outer.addWidget(side)
        self.content = QWidget(); self.content.setMinimumWidth(700)
        self.layout = QVBoxLayout(self.content)
        self.layout.setContentsMargins(28, 20, 28, 24); self.layout.setSpacing(12)
        self.scroll = QScrollArea(); self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame); self.scroll.setWidget(self.content)
        outer.addWidget(self.scroll)
        self.render()

    def _go_section(self, idx):
        for i, b in enumerate(self.buttons):
            b.setObjectName("active" if i == idx else "nav"); b.style().unpolish(b); b.style().polish(b)
        widget = self._sections.get(idx)
        if widget is not None:
            self.scroll.ensureWidgetVisible(widget, 0, 20)

    def _section(self, idx, title, subtitle=""):
        card = QFrame(); card.setObjectName("card")
        box = QVBoxLayout(card)
        head = QLabel(title); head.setStyleSheet("font-size:18px;font-weight:800;"); box.addWidget(head)
        if subtitle:
            box.addWidget(lab(subtitle, f'color:{COLORS["muted"]};'))
        self._sections[idx] = card
        return card, box

    def _metric(self, label, value, detail):
        frame = QFrame(); frame.setObjectName("metric"); box = QVBoxLayout(frame)
        box.addWidget(lab(label.upper(), f'color:{COLORS["muted"]};font-size:10px;font-weight:700;'))
        value_label = QLabel(str(value)); value_label.setObjectName("metricValue"); box.addWidget(value_label)
        box.addWidget(lab(detail, f'color:{COLORS["primary"]};font-size:11px;'))
        return frame

    def render(self):
        summary = self.controller.summary()
        top = QHBoxLayout(); top.addStretch()
        theme = QPushButton("Mode sombre" if self.theme_mode == "light" else "Mode clair")
        theme.setObjectName("iconButton"); theme.setIcon(QIcon(icon_file("yui-theme.svg")))
        theme.clicked.connect(self.toggle_theme); top.addWidget(theme)
        self.layout.addLayout(top)
        title = QLabel("Délai et ponctualité : prédiction du retard")
        title.setStyleSheet("font-size:27px;font-weight:800;"); self.layout.addWidget(title)
        self.layout.addWidget(lab(
            "Modèles réellement entraînés sur données synthétiques tracées (générées depuis les codes "
            "lignes/véhicules V1). Le modèle ne prédit pas la circulation réelle.",
            f'color:{COLORS["muted"]};'))
        if summary["error"]:
            self.layout.addWidget(lab(f"Mode dégradé : {summary['error']}",
                                      f'color:{COLORS["danger"]};font-weight:700;'))

        # KPI réels
        grid = QGridLayout(); grid.setSpacing(12)
        champion_mae = summary["champion_mae"]
        for i, card in enumerate([
            self._metric("Trajets synthétiques", f"{summary['n']:,}".replace(",", " "), f"seed={summary['seed']}"),
            self._metric("Baseline MAE (test)", f"{summary['baseline_mae']} min", "moyenne du train"),
            self._metric("Meilleur modèle", summary["champion"],
                         f"MAE {champion_mae} min" if champion_mae is not None else "non entraîné"),
            self._metric("Anomalies Isolation Forest", summary["compare"]["isolation_forest"],
                         f"règles : {summary['compare']['rules']}"),
        ]):
            grid.addWidget(card, 0, i)
        self.layout.addLayout(grid)

        # Benchmark réel
        card, box = self._section(1, "Benchmark sur jeu de test (entraîné, pas déclaré)",
                                   f"Split reproductible seed={summary['seed']} : train {summary['train_size']} · test {summary['test_size']}. "
                                   "Features sans la cible (anti-fuite) : ligne, véhicule, heure, jour, durée, heure de pointe.")
        table = QTableWidget(len(self.controller.results), 5)
        table.setHorizontalHeaderLabels(["Modèle", "MAE (min)", "RMSE (min)", "R²", "Rôle"])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.verticalHeader().setVisible(False)
        table.setFixedHeight(min(300, 44 + len(self.controller.results) * 28))
        for r, row in enumerate(self.controller.results):
            for c, val in enumerate([row["name"], row["mae"], row.get("rmse", 0), row["r2"], row["role"]]):
                item = QTableWidgetItem(str(val)); item.setToolTip(str(val)); table.setItem(r, c, item)
        box.addWidget(table)
        box.addWidget(mae_chart(self.controller.results))
        self.layout.addWidget(card)

        # Prédiction interactive
        card2, box2 = self._section(2, "Prédire un retard",
                                     "Décrivez un trajet fictif : le modèle champion répond en minutes (estimation synthétique, pas du trafic réel).")
        form = QHBoxLayout()
        self.line_combo = QComboBox(); self.line_combo.addItems(self.controller.lines)
        self.vehicle_combo = QComboBox(); self.vehicle_combo.addItems(self.controller.vehicles)
        self.hour_spin = QSpinBox(); self.hour_spin.setRange(0, 23); self.hour_spin.setValue(8)
        self.weekday_combo = QComboBox()
        self.weekday_combo.addItems(["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"])
        self.weekday_combo.setCurrentIndex(1)
        self.duration_spin = QSpinBox(); self.duration_spin.setRange(5, 180); self.duration_spin.setValue(36)
        self.duration_spin.setSuffix(" min")
        for label, widget in [("Ligne", self.line_combo), ("Véhicule", self.vehicle_combo),
                              ("Heure", self.hour_spin), ("Jour", self.weekday_combo), ("Durée prévue", self.duration_spin)]:
            form.addWidget(lab(label)); form.addWidget(widget)
        predict_btn = QPushButton("Prédire"); predict_btn.setObjectName("primary")
        predict_btn.clicked.connect(self._do_predict)
        form.addWidget(predict_btn); form.addStretch()
        box2.addLayout(form)
        self._predict_label = QLabel("—")
        self._predict_label.setStyleSheet("font-size:20px;font-weight:800;")
        box2.addWidget(self._predict_label)
        self.layout.addWidget(card2)

        # Anomalies : regles vs seuil vs Isolation Forest reel
        card3, box3 = self._section(3, "Anomalies : règles vs statistique vs Isolation Forest",
                                     "La règle métier (retard > 30 min), le seuil statistique (|retard − moyenne| > 18) et un vrai IsolationForest entraîné sur les features.")
        comp = summary["compare"]
        grid3 = QGridLayout(); grid3.setSpacing(12)
        for i, cardm in enumerate([
            self._metric("Alertes par règles", comp["rules"], "retard > 30 min"),
            self._metric("Seuil statistique", comp["ml"], "|retard − moyenne| > 18"),
            self._metric("Isolation Forest", comp["isolation_forest"], "modèle entraîné (contamination 2 %)"),
            self._metric("Divergences règles/seuil", comp["divergences"], "différence symétrique des ensembles"),
        ]):
            grid3.addWidget(cardm, 0, i)
        box3.addLayout(grid3)
        self.layout.addWidget(card3)

        # Données et features (tracabilite)
        card4, box4 = self._section(4, "Données et features : traçabilité",
                                     "Aucune donnée réelle n'est utilisée : le jeu est généré (seed fixe) depuis les codes lignes/véhicules de la base V1.")
        box4.addWidget(lab(f"Source : génération synthétique seed={summary['seed']}, n={summary['n']}, "
                           f"{summary['lines']} lignes et {summary['vehicles']} véhicules repris de la V1. "
                           f"Split : train {summary['train_size']} · test {summary['test_size']}."))
        box4.addWidget(lab("Features (sans fuite) : ligne, véhicule, heure, jour de semaine, durée prévue, indicateur d'heure de pointe (7h, 8h, 17h, 18h). "
                           "La cible est le retard à l'arrivée ; elle n'entre jamais dans les features."))
        box4.addWidget(lab("Note : les prédictions sont des estimations sur données synthétiques. Elles ne prédisent pas la circulation réelle.",
                           f'color:{COLORS["simulation"]};font-weight:700;'))
        self.layout.addWidget(card4)
        self._sections[0] = card4 if False else self._sections.get(0, card4)

        effect = QGraphicsOpacityEffect(self.content); self.content.setGraphicsEffect(effect)
        self.fade = QPropertyAnimation(effect, b"opacity", self)
        self.fade.setDuration(180); self.fade.setStartValue(0.0); self.fade.setEndValue(1.0)
        self.fade.finished.connect(lambda: self.content.setGraphicsEffect(None))
        self.fade.start()

    def _do_predict(self):
        try:
            value = self.controller.predict(
                self.line_combo.currentText(), self.vehicle_combo.currentText(),
                self.hour_spin.value(), self.weekday_combo.currentIndex(), float(self.duration_spin.value()))
        except RuntimeError as exc:
            QMessageBox.warning(self, "Prédiction impossible", str(exc)); return
        self._predict_label.setText(f"Retard prédit : {value} min (estimation synthétique)")

    def toggle_theme(self):
        self.theme_mode = "dark" if self.theme_mode == "light" else "light"
        COLORS.clear(); COLORS.update(THEMES[self.theme_mode])
        self.setStyleSheet(qss_for(self.theme_mode))
        while self.layout.count():
            item = self.layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self._clear(item.layout())
        self.render()

    def _clear(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self._clear(item.layout()); item.layout().deleteLater()


def main():
    app = QApplication(sys.argv); app.setStyle("Fusion")
    mode = os.environ.get("UTAS_THEME", "light")
    splash = SplashScreen(mode)
    screen = app.primaryScreen().availableGeometry()
    splash.move(screen.center() - splash.rect().center()); splash.show()

    def on_ready(window):
        if "--screenshot" in sys.argv:
            path = sys.argv[sys.argv.index("--screenshot") + 1]
            QTimer.singleShot(400, lambda: (window.grab().save(path), app.quit()))

    splash.ready.connect(on_ready)
    splash.start_initialization(Window)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
