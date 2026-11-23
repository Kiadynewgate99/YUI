"""Fenêtre principale de la V1 : sidebar, en-tête et les 9 pages (modules 1 à 9).

La vue ne contient ni SQL ni calcul métier : elle appelle `AppController`,
qui délègue au repository (MySQL par défaut, démo/SQLite en tests explicites).
"""

import os
from datetime import datetime, time, timedelta
from pathlib import Path

from PyQt6.QtCore import QDate, QPropertyAnimation, QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QComboBox, QDateEdit, QDialog, QFileDialog, QFrame, QGraphicsOpacityEffect,
    QGridLayout, QHBoxLayout, QHeaderView, QLabel, QMainWindow, QMessageBox,
    QPushButton, QScrollArea, QStackedWidget, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget,
)

from ..analytics.charts import (
    canvas_delay_by_line, canvas_delay_by_vehicle, canvas_for_dashboard,
    canvas_for_incident_severity, canvas_for_status_donut, canvas_for_timeline,
    canvas_heatmap_line_hour, canvas_podium_lines,
)
from ..controllers.app_controller import AppController
from ..model.entities import Trip
from .forms import (
    IncidentFormDialog, LineFormDialog, SimulationDialog, StopFormDialog,
    TripFormDialog, TripUpdateDialog, VehicleFormDialog,
)
from .status_style import status_style
from .theme import COLORS, THEMES, qss_for

TITLES = [
    "Tableau de bord", "Gestion des lignes", "Gestion des arrêts",
    "Gestion des véhicules", "Gestion et suivi des trajets",
    "Gestion des incidents", "Analyse des retards",
    "Détection des anomalies", "Simulation de perturbations",
]
SUBTITLES = [
    "Vue générale de l'activité du réseau (données MySQL).",
    "Création contrôlée : code unique, désactivation sans perte d’historique.",
    "Association Ligne_Arrets et ordre de passage.",
    "Disponibilité, maintenance et capacité.",
    "Planification, heures réelles et historique conservé.",
    "Filtrage, gravité et traçabilité des perturbations.",
    "Formules du modèle et résultats par ligne / véhicule.",
    "Alertes explicables : seuils et récurrence.",
    "Résultats violets séparés du réel, sans écriture en base.",
]
# Libellés courts de la sidebar.
NAV = [
    "Tableau de bord", "Lignes", "Arrêts", "Véhicules", "Trajets",
    "Incidents", "Analyse des retards", "Détection des anomalies", "Simulation",
]
NAV_ICONS = [
    "yui-dashboard.svg", "yui-lines.svg", "yui-stops.svg", "yui-vehicles.svg",
    "yui-trips.svg", "yui-incidents.svg", "yui-analytics.svg",
    "yui-anomalies.svg", "yui-simulation.svg",
]


def icon_file(name):
    # v1/views/main_window.py -> UTAS_final/assets/icons/<name>
    return str(Path(__file__).resolve().parents[2] / "assets" / "icons" / name)


def badge(key):
    icon, label, _kind = status_style(key)
    return f"{icon} {label}"


class MainWindow(QMainWindow):
    def __init__(self, controller=None):
        super().__init__()
        self.controller = controller or AppController()
        self.theme_mode = os.environ.get("UTAS_THEME", "light")
        COLORS.clear()
        COLORS.update(THEMES[self.theme_mode])
        self.current_idx = 0
        self._sim_result = None
        self._filter_start = datetime(2026, 11, 24)
        self._filter_end = datetime(2026, 12, 1)  # Borne exclusive.
        self._filter_line_id = None
        self._current_table = None
        # Layout large par défaut ; resizeEvent recalcule selon la largeur réelle.
        self._wide_layout = True
        self._resize_timer = QTimer(self)
        self._resize_timer.setSingleShot(True)
        self._resize_timer.timeout.connect(self._apply_responsive)

        self.setWindowTitle("Yui : Analyse et gestion des transports urbains")
        self.resize(1180, 760)
        self.setMinimumSize(980, 640)
        self.setStyleSheet(qss_for(self.theme_mode))
        self.build()

    # -- coquille (sidebar + contenu défilant) --------------------------------

    def build(self):
        root = QWidget()
        self.setCentralWidget(root)
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(240)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(22, 24, 16, 20)
        sl.setSpacing(5)

        brand = QLabel("YUI\nUrban Transport Analytics")
        brand.setStyleSheet(
            "background:transparent;color:#F1F5F9;font-size:15px;"
            "font-weight:800;padding-bottom:22px;"
        )
        sl.addWidget(brand)

        tag = QLabel("RESPONSABLE DU RÉSEAU")
        tag.setStyleSheet(
            "color:#94A3B8;font-size:10px;font-weight:700;letter-spacing:1px;"
        )
        sl.addWidget(tag)
        sl.addSpacing(8)

        self.buttons = []
        for i, label in enumerate(NAV):
            button = QPushButton(label)
            button.setIcon(QIcon(icon_file(NAV_ICONS[i])))
            button.setIconSize(button.sizeHint())
            button.setObjectName("active" if i == 0 else "nav")
            button.clicked.connect(lambda _checked, idx=i: self.show_module(idx))
            self.buttons.append(button)
            sl.addWidget(button)
        sl.addStretch()
        outer.addWidget(side)  # Sidebar visible : unique navigation (sans pied de page).

        self.content = QWidget()
        self.content.setMinimumWidth(700)
        self.layout = QVBoxLayout(self.content)
        self.layout.setContentsMargins(28, 20, 28, 24)
        self.layout.setSpacing(12)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(self.content)
        outer.addWidget(scroll)

        self.show_module(0)

    def clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self.clear_layout(item.layout())
                item.layout().deleteLater()

    def _filters(self):
        return self._filter_start, self._filter_end, self._filter_line_id, None

    def show_module(self, idx):
        self.controller.repo.refresh()  # Ne jamais afficher un miroir périmé.
        self.current_idx = idx
        for i, button in enumerate(self.buttons):
            button.setObjectName("active" if i == idx else "nav")
            button.style().unpolish(button)
            button.style().polish(button)
        self.clear_layout(self.layout)

        # Barre supérieure : thème seul (pas de titre dupliqué, pas de bulle source).
        top = QHBoxLayout()
        top.addStretch()
        theme_button = QPushButton(
            "Mode sombre" if self.theme_mode == "light" else "Mode clair"
        )
        theme_button.setObjectName("iconButton")
        theme_button.setIcon(QIcon(icon_file("yui-theme.svg")))
        theme_button.setToolTip("Basculer le thème clair/sombre")
        theme_button.clicked.connect(self.toggle_theme)
        top.addWidget(theme_button)
        self.layout.addLayout(top)

        # En-tête de page : un seul titre.
        header = QVBoxLayout()
        title = QLabel(TITLES[idx])
        title.setStyleSheet("font-size:27px;font-weight:800;")
        header.addWidget(title)
        subtitle = QLabel(SUBTITLES[idx])
        subtitle.setStyleSheet(f'color:{COLORS["muted"]};font-size:13px;')
        header.addWidget(subtitle)
        self.layout.addLayout(header)

        if idx == 0:
            self.dashboard()
        elif idx == 6:
            self.analysis()
        elif idx == 7:
            self.alert_view()
        elif idx == 8:
            self.simulation_page()
        else:
            self.module_table(idx)

        # Fondu d'entrée, sans effet résiduel (zones noires) entre les pages.
        if getattr(self, "_fade", None) is not None and (
            self._fade.state() == QPropertyAnimation.State.Running
        ):
            self._fade.stop()
        self.content.setGraphicsEffect(None)
        effect = QGraphicsOpacityEffect(self.content)
        self.content.setGraphicsEffect(effect)
        self._fade = QPropertyAnimation(effect, b"opacity", self)
        self._fade.setDuration(180)
        self._fade.setStartValue(0.0)
        self._fade.setEndValue(1.0)
        self._fade.finished.connect(
            lambda: self.content.setGraphicsEffect(None)
        )
        self._fade.start()

    def _is_wide(self):
        return self.width() >= 1150

    def resizeEvent(self, event):
        super().resizeEvent(event)
        wide = self._is_wide()
        if wide != getattr(self, "_wide_layout", wide):
            self._wide_layout = wide
            # Debounce : reconstruire une seule fois après le redimensionnement.
            self._resize_timer.start(180)

    def _apply_responsive(self):
        if getattr(self, "layout", None) is not None:
            self.show_module(self.current_idx)

    def toggle_theme(self):
        self.theme_mode = "dark" if self.theme_mode == "light" else "light"
        COLORS.clear()
        COLORS.update(THEMES[self.theme_mode])
        self.setStyleSheet(qss_for(self.theme_mode))
        self.show_module(self.current_idx)

    def metric_card(self, label, value, detail, color=None):
        color = color or COLORS["primary"]
        frame = QFrame()
        frame.setObjectName("metric")
        layout = QVBoxLayout(frame)
        title = QLabel(label.upper())
        title.setStyleSheet(
            f'color:{COLORS["muted"]};font-size:10px;font-weight:700;'
        )
        layout.addWidget(title)
        value_label = QLabel(str(value))
        value_label.setObjectName("metricValue")
        layout.addWidget(value_label)
        detail_label = QLabel(detail)
        detail_label.setStyleSheet(f"color:{color};font-size:11px;")
        layout.addWidget(detail_label)
        return frame

    def _run_crud(self, action, success):
        try:
            action()
        except ValueError as exc:
            QMessageBox.warning(self, "Opération refusée", str(exc))
            return
        except Exception as exc:  # Erreurs SQL (doublon, FK…) : jamais de crash silencieux.
            QMessageBox.warning(
                self, "Base de données", f"Opération refusée par MySQL : {exc}"
            )
            return
        self.show_module(self.current_idx)
        QMessageBox.information(self, "Yui", success)

    # -- page tableau de bord ---------------------------------------------------

    def _apply_filters(self):
        self._filter_start = datetime.combine(
            self._date_from.date().toPyDate(), time.min
        )
        self._filter_end = datetime.combine(
            self._date_to.date().toPyDate(), time.min
        ) + timedelta(days=1)
        self._filter_line_id = self._line_combo.currentData()
        self.show_module(self.current_idx)

    def dashboard(self):
        start, end, line_id, _ = self._filters()
        metrics = self.controller.dashboard(start, end, line_id)
        trips = self.controller.filtered_trips(start, end, line_id)
        trip_ids = {t.id for t in trips}
        incidents = [
            i for i in self.controller.repo.incidents if i.trip_id in trip_ids
        ]

        toolbar = QHBoxLayout()
        scope = QLabel(f"Période : {start:%d/%m/%Y} → {end - timedelta(days=1):%d/%m/%Y}")
        scope.setStyleSheet(
            f'color:{COLORS["muted"]};font-size:12px;font-weight:700;'
        )
        toolbar.addWidget(scope)

        last_day = end - timedelta(days=1)
        self._date_from = QDateEdit(QDate(start.year, start.month, start.day))
        self._date_from.setCalendarPopup(True)
        self._date_from.setFixedWidth(128)
        self._date_from.setDisplayFormat("dd/MM/yyyy")
        self._date_to = QDateEdit(QDate(last_day.year, last_day.month, last_day.day))
        self._date_to.setCalendarPopup(True)
        self._date_to.setFixedWidth(128)
        self._date_to.setDisplayFormat("dd/MM/yyyy")

        self._line_combo = QComboBox()
        self._line_combo.addItem("Toutes les lignes", None)
        for line in self.controller.repo.lines:
            self._line_combo.addItem(line.code, line.id)
        if line_id is not None:
            self._line_combo.setCurrentIndex(self._line_combo.findData(line_id))

        self._date_from.dateChanged.connect(lambda *_: self._apply_filters())
        self._date_to.dateChanged.connect(lambda *_: self._apply_filters())
        self._line_combo.currentIndexChanged.connect(
            lambda *_: self._apply_filters()
        )
        toolbar.addWidget(self._date_from)
        toolbar.addWidget(QLabel("→"))
        toolbar.addWidget(self._date_to)
        toolbar.addWidget(self._line_combo)
        toolbar.addStretch()

        focus = QComboBox()
        focus.addItems([
            "Tous les graphiques", "Retards par ligne", "Évolution temporelle",
            "Répartition des trajets", "Incidents par gravité",
        ])
        focus.currentIndexChanged.connect(self.select_chart)
        focus.setMinimumWidth(190)
        toolbar.addWidget(focus)
        self.layout.addLayout(toolbar)

        repo = self.controller.repo
        cards = [
            ("Lignes actives", metrics["active_lines"],
             f"sur {len(repo.lines)} lignes", COLORS["success"]),
            ("Véhicules disponibles", metrics["available_vehicles"],
             f"sur {metrics['total_vehicles']} inventoriés", COLORS["primary"]),
            ("Trajets réalisés", metrics["completed"],
             f"sur {metrics['total_trips']} trajets filtrés", COLORS["simulation"]),
            ("Trajets annulés", metrics["cancelled"],
             "conservés en historique", COLORS["warning"]),
            ("Taux de ponctualité", f"{metrics['punctuality']}%",
             f"seuil configurable : {self.controller.thresholds['punctuality']} min",
             COLORS["success"]),
            ("Retard moyen", f"{metrics['mean_delay']} min",
             "à l’arrivée (réalisés)", COLORS["warning"]),
            ("Incidents", metrics["incidents"],
             "sur la période filtrée", COLORS["danger"]),
            ("Taux d’annulation", f"{metrics['cancellation_rate']}%",
             "période filtrée", COLORS["info"]),
        ]
        grid = QGridLayout()
        grid.setSpacing(12)
        for i, card in enumerate(cards):
            grid.addWidget(self.metric_card(*card), i // 4, i % 4)
        self.layout.addLayout(grid)

        factories = [
            ("Comparaison des retards moyens par ligne",
             lambda: canvas_for_dashboard(repo, trips)),
            ("Évolution au fil du temps",
             lambda: canvas_for_timeline(repo, trips)),
            ("Répartition des trajets",
             lambda: canvas_for_status_donut(repo, trips)),
            ("Concentration des incidents",
             lambda: canvas_for_incident_severity(repo, incidents)),
        ]
        self.chart_stack = QStackedWidget()
        all_page = QWidget()
        all_layout = QVBoxLayout(all_page)
        row, row2 = QHBoxLayout(), QHBoxLayout()
        for i, (title, factory) in enumerate(factories):
            card = QFrame()
            card.setObjectName("card")
            card.setMinimumHeight(200)
            box = QVBoxLayout(card)
            box.addWidget(QLabel(title))
            box.addWidget(factory())
            if self._is_wide():
                (row if i < 2 else row2).addWidget(card, 1)
            else:
                single_row = QHBoxLayout()
                single_row.addWidget(card, 1)
                all_layout.addLayout(single_row)

            page = QWidget()
            page_layout = QVBoxLayout(page)
            single = QFrame()
            single.setObjectName("card")
            single.setMinimumHeight(310)
            single_box = QVBoxLayout(single)
            single_box.addWidget(QLabel(title))
            single_box.addWidget(factory())
            page_layout.addWidget(single)
            self.chart_stack.addWidget(page)

        if self._is_wide():
            all_layout.addLayout(row)
            all_layout.addLayout(row2)
        # Insère la page « tous » en première position.
        self.chart_stack.insertWidget(0, all_page)
        self.layout.addWidget(self.chart_stack)

        bar = QHBoxLayout()
        note = QLabel(
            "Les données sont fictives (seed). Les graphiques sont calculés "
            "depuis MySQL et filtrés comme les KPI."
        )
        note.setWordWrap(True)
        note.setStyleSheet(
            f'background:{COLORS["info_bg"]};color:{COLORS["info"]};'
            "padding:8px;border-radius:8px;"
        )
        bar.addWidget(note)
        reset = QPushButton("Réinitialiser les données")
        reset.setObjectName("secondary")
        reset.setIcon(QIcon(icon_file("yui-refresh.svg")))
        reset.clicked.connect(self.reset_demo)
        bar.addWidget(reset)
        self.layout.addLayout(bar)

    def select_chart(self, index):
        if hasattr(self, "chart_stack"):
            self.chart_stack.setCurrentIndex(index)

    def reset_demo(self):
        answer = QMessageBox.question(
            self, "Réinitialiser les données",
            "Remplacer les données MySQL par le jeu de démonstration initial ?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.controller.reset_demo()
            self.show_module(self.current_idx)

    # -- pages tableaux CRUD ----------------------------------------------------

    def _selected_id(self):
        table = self._current_table
        if table is None or table.currentRow() < 0:
            return None
        item = table.item(table.currentRow(), 0)
        try:
            return int(item.text()) if item else None
        except ValueError:
            return None

    def _vehicle_label(self, vehicle_id):
        return next(
            (v.registration for v in self.controller.repo.vehicles
             if v.id == vehicle_id),
            f"VH-{vehicle_id}",
        )

    def module_table(self, idx):
        repo = self.controller.repo
        start, end, line_id, _ = self._filters()
        trips_filtered = self.controller.filtered_trips(start, end, line_id)

        frame = QFrame()
        frame.setObjectName("card")
        layout = QVBoxLayout(frame)
        actions = QHBoxLayout()
        actions.addWidget(
            QLabel("Données MySQL : " + TITLES[idx].split()[-1].lower())
        )
        actions.addStretch()

        add_button = None
        if idx == 1:
            add_button = QPushButton("+ Ajouter une ligne")
            add_button.clicked.connect(self.add_line)
        elif idx == 2:
            add_button = QPushButton("+ Ajouter un arrêt")
            add_button.clicked.connect(self.add_stop)
        elif idx == 3:
            add_button = QPushButton("+ Ajouter un véhicule")
            add_button.clicked.connect(self.add_vehicle)
        elif idx == 4:
            add_button = QPushButton("+ Planifier un trajet")
            add_button.clicked.connect(self.add_trip)
            update = QPushButton("Mettre à jour la sélection")
            update.setObjectName("secondary")
            update.clicked.connect(self.update_selected_trip)
            actions.addWidget(update)
        elif idx == 5:
            add_button = QPushButton("+ Signaler un incident")
            add_button.clicked.connect(self.add_incident)
        if add_button is not None:
            add_button.setObjectName("primary")
            actions.addWidget(add_button)
        if idx == 1:
            deactivate = QPushButton("Désactiver la sélection")
            deactivate.setObjectName("secondary")
            deactivate.clicked.connect(self.deactivate_selected_line)
            actions.addWidget(deactivate)
        if add_button is None and idx not in (4,):
            refresh = QPushButton("Actualiser")
            refresh.setObjectName("primary")
            refresh.clicked.connect(lambda: self.show_module(idx))
            actions.addWidget(refresh)
        layout.addLayout(actions)

        if idx == 1:
            rows = [
                (
                    str(x.id), f"{x.code} · {x.name}", f"{x.start} → {x.end}",
                    badge("disponible") if x.active else badge("indisponible"),
                    "RG-LIG-01" if x.active else "RG-LIG-03",
                )
                for x in repo.lines
            ]
        elif idx == 2:
            serving = {}
            for lid, stops in repo.line_stops.items():
                for stop in stops:
                    serving.setdefault(stop, []).append(f"L0{lid}")
            rows = [
                (
                    str(i + 1), name, ", ".join(serving.get(name, [])) or "—",
                    badge("disponible"),
                    "RG-ARR-01" if len(serving.get(name, [])) > 1 else "RG-ARR-03",
                )
                for i, name in enumerate(repo.stops)
            ]
        elif idx == 3:
            rows = [
                (
                    str(v.id), v.registration, f"{v.kind} · {v.capacity} places",
                    badge(v.status),
                    "RG-VEH-03" if v.status in ("maintenance", "indisponible")
                    else "RG-VEH-04",
                )
                for v in repo.vehicles
            ]
        elif idx == 4:
            rule = {
                "annule": "RG-TRA-05", "realise": "RG-ANA-08",
                "interrompu": "RG-ANA-07",
            }
            rows = [
                (
                    str(t.id), f"L0{t.line_id} · {t.planned_start:%d/%m %H:%M}",
                    f"{self._vehicle_label(t.vehicle_id)} · → {t.planned_end:%H:%M}",
                    badge(t.status), rule.get(t.status, "RG-TRA-02"),
                )
                for t in trips_filtered
            ]
        else:
            rows = [
                (
                    str(i.id), i.type, i.description, i.severity,
                    f"{i.duration} min · trajet {i.trip_id}",
                )
                for i in repo.incidents
            ]

        table = QTableWidget()
        self._current_table = table
        table.setAlternatingRowColors(True)
        table.setShowGrid(False)
        table.verticalHeader().setVisible(False)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setColumnCount(5)
        table.setHorizontalHeaderLabels(
            ["ID", "CODE / NOM", "DÉTAIL", "STATUT", "RÈGLE MÉTIER"]
        )
        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, val in enumerate(row):
                item = QTableWidgetItem(str(val))
                item.setToolTip(str(val))
                table.setItem(r, c, item)
        layout.addWidget(table)
        self.layout.addWidget(frame)

    # -- actions des tableaux ---------------------------------------------------

    def add_line(self):
        dialog = LineFormDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        code, name, start, end = dialog.values()
        self._run_crud(
            lambda: self.controller.create_line(code, start, end, name),
            "La ligne a été enregistrée dans MySQL.",
        )

    def add_stop(self):
        dialog = StopFormDialog(self.controller.repo.lines, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        name, line_id, position = dialog.values()
        self._run_crud(
            lambda: self.controller.create_stop(name, line_id, position),
            "Arrêt enregistré dans MySQL.",
        )

    def add_vehicle(self):
        dialog = VehicleFormDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        reg, kind, capacity, status = dialog.values()
        self._run_crud(
            lambda: self.controller.create_vehicle(reg, kind, capacity, status),
            "Véhicule enregistré dans MySQL.",
        )

    def add_trip(self):
        dialog = TripFormDialog(
            self.controller.repo.lines, self.controller.repo.vehicles, self
        )
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        line_id, vehicle_id, start, end = dialog.values()
        trip = Trip(0, line_id, vehicle_id, start, end)
        self._run_crud(
            lambda: self.controller.create_trip(trip),
            "Trajet planifié dans MySQL.",
        )

    def update_selected_trip(self):
        trip_id = self._selected_id()
        trip = next(
            (t for t in self.controller.repo.trips if t.id == trip_id), None
        )
        if trip is None:
            QMessageBox.warning(
                self, "Sélection requise",
                "Sélectionnez un trajet dans le tableau.",
            )
            return
        dialog = TripUpdateDialog(trip, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        actual_start, actual_end, status = dialog.values()
        self._run_crud(
            lambda: self.controller.update_trip(
                trip_id, actual_start, actual_end, status
            ),
            "Trajet mis à jour dans MySQL.",
        )

    def deactivate_selected_line(self):
        line_id = self._selected_id()
        if line_id is None:
            QMessageBox.warning(
                self, "Sélection requise",
                "Sélectionnez une ligne dans le tableau.",
            )
            return
        self._run_crud(
            lambda: self.controller.deactivate_line(line_id),
            "Ligne désactivée : l’historique est conservé.",
        )

    def add_incident(self):
        dialog = IncidentFormDialog(self.controller.repo.trips, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        trip_id, when, type_, description, severity, duration = dialog.values()
        self._run_crud(
            lambda: self.controller.create_incident(
                trip_id, when, type_, description, severity, duration
            ),
            "Incident enregistré dans MySQL.",
        )

    # -- page analyse des retards ----------------------------------------------

    def _mini_table(self, headers, rows):
        table = QTableWidget(len(rows), len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        table.verticalHeader().setVisible(False)
        table.setShowGrid(False)
        for r, row in enumerate(rows):
            for c, val in enumerate(row):
                table.setItem(r, c, QTableWidgetItem(str(val)))
        return table

    def analysis(self):
        """Page Analyse des retards : KPI, barres triées, heatmap, insights, tableaux.

        Les agrégats viennent de `AppController.analysis()` (pandas
        groupby/pivot_table) ; les formules vivent dans un bouton d'aide
        (plus en tête de page).
        """
        start, end, line_id, _ = self._filters()
        data = self.controller.analysis(start, end, line_id)
        metrics = data["metrics"]
        by_line = data["delay_by_line"]
        by_vehicle = data["delay_by_vehicle"]
        alerts = self.controller.alerts(start, end, line_id)
        threshold = self.controller.thresholds["punctuality"]

        # Barre d'actions : aide formules + export CSV réel (DataFrame pandas).
        actions = QHBoxLayout()
        help_btn = QPushButton("Formules")
        help_btn.setObjectName("secondary")
        help_btn.clicked.connect(self._show_formulas)
        export_btn = QPushButton("Exporter en CSV")
        export_btn.setObjectName("secondary")
        export_btn.clicked.connect(lambda: self._export_analysis_csv(data))
        actions.addWidget(help_btn)
        actions.addWidget(export_btn)
        actions.addStretch()
        self.layout.addLayout(actions)

        # 4 KPI en tête (mêmes cartes que le dashboard).
        code_to_id = {line.code: line.id for line in self.controller.repo.lines}
        evaluated = metrics["completed"]  # Réalisés (les interrompus ne sont pas évaluables).
        grid = QGridLayout()
        grid.setSpacing(12)
        cards = [
            ("Retard moyen", f"{metrics['mean_delay']} min",
             f"{evaluated} trajets évaluables", COLORS["warning"]),
            ("Taux de ponctualité", f"{metrics['punctuality']}%",
             f"seuil : {threshold} min", COLORS["success"]),
            ("Taux d’annulation", f"{metrics['cancellation_rate']}%",
             f"{metrics['cancelled']} trajet(s) annulé(s)", COLORS["simulation"]),
            ("Alertes", len(alerts),
             f"dont {sum(1 for a in alerts if a[1] == 'RG-ANO-02')} retards majeurs",
             COLORS["danger"]),
        ]
        for i, card in enumerate(cards):
            grid.addWidget(self.metric_card(*card), 0, i)
        self.layout.addLayout(grid)

        # Graphiques pandas triés (ligne avec seuil + drill-down, véhicule).
        def drill_to_line(chosen_id):
            self._filter_line_id = chosen_id
            self.show_module(4)

        row = QHBoxLayout() if self._is_wide() else QVBoxLayout()
        for title, canvas in [
            (f"Retard moyen par ligne (seuil {threshold:g} min) : cliquez une barre",
             canvas_delay_by_line(by_line, threshold, code_to_id, drill_to_line)),
            ("Retard moyen par véhicule", canvas_delay_by_vehicle(by_vehicle)),
        ]:
            card = QFrame()
            card.setObjectName("card")
            card.setMinimumHeight(230)
            box = QVBoxLayout(card)
            box.addWidget(QLabel(title))
            box.addWidget(canvas)
            row.addWidget(card, 1)
        self.layout.addLayout(row)

        # Heatmap horaire + insights automatiques.
        row2 = QHBoxLayout() if self._is_wide() else QVBoxLayout()
        heat_card = QFrame()
        heat_card.setObjectName("card")
        heat_card.setMinimumHeight(230)
        heat_box = QVBoxLayout(heat_card)
        heat_box.addWidget(QLabel("Quand les retards explosent : ligne x heure"))
        heat_box.addWidget(canvas_heatmap_line_hour(data["heatmap"]))
        row2.addWidget(heat_card, 1)

        insight_card = QFrame()
        insight_card.setObjectName("card")
        insight_card.setMinimumHeight(340)
        insight_box = QVBoxLayout(insight_card)
        insight_box.addWidget(QLabel("Podium des retards : le Top 3 par catégorie"))
        if by_line:
            insight_box.addWidget(canvas_podium_lines(by_line))

        def add_section(title, items):
            if not items:
                return
            head = QLabel(title.upper())
            head.setStyleSheet(
                f"font-weight:700;color:{COLORS['muted']};font-size:11px;"
            )
            insight_box.addWidget(head)
            for rank, text in enumerate(items, 1):
                lbl = QLabel(f"{rank}. {text}")
                lbl.setWordWrap(True)
                insight_box.addWidget(lbl)
            insight_box.addSpacing(6)

        # Catégorie 1 : top 3 des lignes les plus en retard.
        top_lines = sorted(
            by_line.items(), key=lambda kv: kv[1], reverse=True
        )[:3]
        add_section(
            "Top 3 : lignes les plus en retard",
            [f"{code} : {value} min" for code, value in top_lines],
        )
        # Catégorie 2 : top 3 des véhicules les plus en retard.
        top_vehicles = sorted(
            by_vehicle.items(), key=lambda kv: kv[1], reverse=True
        )[:3]
        add_section(
            "Top 3 : véhicules les plus en retard",
            [f"{reg} : {value} min" for reg, value in top_vehicles],
        )
        # Catégorie 3 : top 3 des trajets les plus tardifs (retard d'arrivée réel).
        realised = sorted(
            (t for t in data["trips"] if t.status == "realise" and t.actual_end),
            key=lambda t: (t.actual_end - t.planned_end),
            reverse=True,
        )[:3]
        add_section(
            "Top 3 : trajets les plus tardifs",
            [
                f"n°{t.id} ({self._vehicle_label(t.vehicle_id)}) : "
                f"+{(t.actual_end - t.planned_end).total_seconds() / 60:.0f} min"
                for t in realised
            ],
        )
        # Catégorie 4 : incidents par ligne (top 3).
        top_incidents = sorted(
            ((c, n) for c, n in data["incidents_by_line"].items() if n > 0),
            key=lambda kv: kv[1],
            reverse=True,
        )[:3]
        add_section(
            "Incidents : lignes les plus touchées",
            [f"{code} : {n} incident(s)" for code, n in top_incidents],
        )
        # Catégorie 5 : alertes par règle.
        if alerts:
            counts = {
                code: sum(1 for a in alerts if a[1] == code)
                for code in ("RG-ANO-01", "RG-ANO-02", "RG-ANO-03")
            }
            add_section(
                "Alertes par règle",
                [f"{code} : {n}" for code, n in counts.items() if n > 0]
                or [f"{len(alerts)} au total"],
            )
        if not (top_lines or top_vehicles or realised or top_incidents or alerts):
            lbl = QLabel("Aucun trajet évaluable sur le périmètre filtré.")
            lbl.setWordWrap(True)
            insight_box.addWidget(lbl)
        insight_box.addStretch()
        row2.addWidget(insight_card, 1)
        self.layout.addLayout(row2)

        # Tableaux compacts (hauteur bornée, min/max mis en valeur).
        tables_card = QFrame()
        tables_card.setObjectName("card")
        tables_box = QVBoxLayout(tables_card)
        tables_box.addWidget(QLabel("Détails par ligne et par véhicule (triés)"))

        line_rows = [(c, v) for c, v in sorted(by_line.items(), key=lambda kv: kv[1])]
        line_table = self._mini_table(["Ligne", "Retard moyen (min)"], line_rows)
        line_table.setFixedHeight(min(340, 44 + len(line_rows) * 27))
        line_table.itemDoubleClicked.connect(
            lambda _item: drill_to_line(
                code_to_id.get(
                    line_table.item(line_table.currentRow(), 0).text()
                )
            )
        )
        tables_box.addWidget(line_table)

        vehicle_rows = [
            (reg, v) for reg, v in sorted(by_vehicle.items(), key=lambda kv: kv[1])
        ]
        vehicle_table = self._mini_table(
            ["Véhicule", "Retard moyen (min)"], vehicle_rows
        )
        vehicle_table.setFixedHeight(min(380, 44 + len(vehicle_rows) * 27))
        tables_box.addWidget(vehicle_table)

        tables_box.addWidget(
            self._mini_table(
                ["Ligne", "Incidents"],
                sorted(data["incidents_by_line"].items()),
            )
        )
        self.layout.addWidget(tables_card)

    def _show_formulas(self):
        QMessageBox.information(
            self, "Formules (module 6)",
            "Retard départ = départ réel − départ prévu\n"
            "Retard arrivée = arrivée réelle − arrivée prévue\n"
            "Durée réelle = arrivée réelle − départ réel\n"
            "Écart durée = durée réelle − durée prévue\n"
            "Taux de ponctualité = trajets ponctuels / trajets évaluables × 100\n"
            "Un trajet est ponctuel si son retard d'arrivée est inférieur "
            "ou égal au seuil configuré.",
        )

    def _export_analysis_csv(self, data):
        """Exporte le DataFrame pandas de l'analyse (trajets filtrés) en CSV."""
        # Import paresseux : pandas est lourd, inutile au démarrage du splash.
        from ..analytics.pandas_analysis import trips_dataframe

        path, _ = QFileDialog.getSaveFileName(
            self, "Exporter l’analyse en CSV", "analyse-retards.csv", "CSV (*.csv)"
        )
        if not path:
            return
        df = trips_dataframe(
            data["trips"], self.controller.repo.lines, self.controller.repo.vehicles
        )
        df.to_csv(path, index=False)
        QMessageBox.information(self, "Yui", f"Export enregistré : {path}")

    def alert_view(self):
        start, end, line_id, _ = self._filters()
        frame = QFrame()
        frame.setObjectName("card")
        layout = QVBoxLayout(frame)
        layout.addWidget(QLabel("Alertes explicables"))
        alerts = self.controller.alerts(start, end, line_id)
        if not alerts:
            layout.addWidget(QLabel("Aucune anomalie sur le périmètre filtré."))
        for sev, code, msg in alerts:
            label = QLabel(f"[{sev.upper()}] {code} · {msg}")
            bg = COLORS["danger_bg"] if sev == "danger" else COLORS["warning_bg"]
            fg = COLORS["danger"] if sev == "danger" else COLORS["warning"]
            label.setStyleSheet(
                f"padding:12px;background:{bg};color:{fg};border-radius:7px;"
            )
            layout.addWidget(label)
        self.layout.addWidget(frame)

    # -- page simulation ---------------------------------------------------------

    def simulation_page(self):
        frame = QFrame()
        frame.setObjectName("card")
        layout = QVBoxLayout(frame)
        if self._sim_result is None:
            layout.addWidget(QLabel("Aucune simulation lancée"))
            layout.addWidget(QLabel(
                "Définissez une indisponibilité de véhicule : les trajets "
                "impactés seront signalés sans aucune écriture en base MySQL."
            ))
            run = QPushButton("Lancer une perturbation")
            run.setObjectName("primary")
            run.clicked.connect(self.launch_simulation)
            layout.addWidget(run)
        else:
            result = self._sim_result
            layout.addWidget(QLabel(result.get("label", "Perturbation personnalisée")))
            layout.addWidget(QLabel(
                f"Véhicule {self._vehicle_label(result['vehicle_id'])} indisponible du "
                f"{result['start']:%d/%m/%Y %H:%M} au {result['end']:%d/%m/%Y %H:%M}"
            ))
            layout.addWidget(QLabel(
                "Trajets concernés : "
                + (", ".join(map(str, result["impacted_trip_ids"])) or "aucun")
            ))
            layout.addWidget(QLabel("\n".join("• " + x for x in result["hypotheses"])))
            layout.addWidget(QLabel(
                "Aucune donnée historique n’a été modifiée "
                "(lecture seule sur MySQL)."
            ))
            run = QPushButton("Lancer une autre perturbation")
            run.setObjectName("primary")
            run.clicked.connect(self.launch_simulation)
            layout.addWidget(run)
        self.layout.addWidget(frame)

    def launch_simulation(self):
        dialog = SimulationDialog(self.controller.repo.vehicles, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return  # L'état vide / le résultat précédent reste affiché.
        vehicle_id, start, end, label = dialog.values()
        self._sim_result = self.controller.simulate_custom(
            vehicle_id, start, end, label
        )
        self.show_module(8)
