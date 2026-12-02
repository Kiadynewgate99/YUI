"""Yui V2 : laboratoire réseau branché sur la base V1 (MySQL).

Le graphe est construit depuis les arrêts/lignes/trajets V1
(v2/model/graph.py:build_graph_from_repository). Aucune donnée recopiée en dur :
les KPI, le dessin, les parcours et l'affectation se recalculent depuis la base.
"""
import os
import sys
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QPointF
from PyQt6.QtGui import QColor, QFont, QIcon, QPainter, QPen
from PyQt6.QtWidgets import (
    QApplication, QComboBox, QFrame, QGridLayout, QGraphicsOpacityEffect, QHBoxLayout,
    QLabel, QMainWindow, QPushButton, QScrollArea, QTableWidget, QTableWidgetItem,
    QHeaderView, QTextEdit, QVBoxLayout, QWidget,
)

from .controllers.graph_controller import GraphController
from .views.theme import COLORS, THEMES, qss_for
from .views.splash import SplashScreen

NAV = ["Vue d'ensemble", "Graphe", "Parcours", "Itinéraire", "Optimisation"]
NAV_ICONS = ["yui-dashboard.svg", "yui-lines.svg", "yui-analytics.svg", "yui-trips.svg", "yui-refresh.svg"]


def icon_file(name):
    return str(Path(__file__).resolve().parents[1] / "assets" / "icons" / name)


def lab(text, style=""):
    widget = QLabel(text)
    widget.setStyleSheet(style)
    return widget


class GraphCanvas(QWidget):
    """Graphe interactif : pan (glisser), zoom (molette), clic sur un sommet = details.

    Coordonnees logiques fixes (940x540) projetees depuis lat/lon du dataset ;
    le widget applique translation + echelle. Le PCC est surligne en or avec des
    fleches directionnelles pointees vers le sommet cible.
    """

    VW, VH = 940.0, 540.0

    def __init__(self, controller, on_node_selected=None):
        super().__init__()
        self.controller = controller
        self.on_node_selected = on_node_selected
        self.highlight = []
        self.start = None
        self.goal = None
        self.bfs_order = []
        self.selected = None
        self.scale = 1.0
        self.offset = QPointF(0, 0)
        self._drag_start = None
        self._drag_offset = None
        self._moved = False
        self.setMinimumHeight(440)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setToolTip("Glisser pour deplacer, molette pour zoomer, cliquer un arret pour ses details")

    # -- geometrie ---------------------------------------------------------
    def _positions(self):
        stops = list(self.controller.graph.adj.keys())
        coords = {}
        try:
            coords = self.controller.stop_coordinates()
        except Exception:
            coords = {}
        pos = {}
        if stops and all(s in coords for s in stops):
            lats = [coords[s][0] for s in stops]; lons = [coords[s][1] for s in stops]
            lat0, lat1, lon0, lon1 = min(lats), max(lats), min(lons), max(lons)
            mx, my = 84, 52
            for s in stops:
                lat, lon = coords[s]
                x = mx + (lon - lon0) / max(1e-9, lon1 - lon0) * (self.VW - 2 * mx)
                y = my + (lat1 - lat) / max(1e-9, lat1 - lat0) * (self.VH - 2 * my)
                pos[s] = QPointF(x, y)
            return pos
        import math
        for i, stop in enumerate(stops):
            angle = -math.pi / 2 + 2 * math.pi * i / max(1, len(stops))
            pos[stop] = QPointF(self.VW / 2 + self.VW * 0.36 * math.cos(angle),
                                self.VH / 2 + self.VH * 0.34 * math.sin(angle))
        return pos

    def _fit_scale(self):
        return min(self.width() / self.VW, self.height() / self.VH) if self.width() and self.height() else 1.0

    def node_widget_pos(self, stop):
        """Position widget (pixels Qt) d'un sommet — utile aux tests et au survol."""
        point = self._positions().get(stop)
        if point is None:
            return None
        s = self.scale * self._fit_scale()
        base_x = (self.width() - self.VW * self._fit_scale()) / 2
        base_y = (self.height() - self.VH * self._fit_scale()) / 2
        return QPointF(base_x + self.offset.x() + point.x() * s,
                       base_y + self.offset.y() + point.y() * s)

    def _to_logical(self, widget_point):
        s = self.scale * self._fit_scale()
        base_x = (self.width() - self.VW * self._fit_scale()) / 2
        base_y = (self.height() - self.VH * self._fit_scale()) / 2
        return QPointF((widget_point.x() - base_x - self.offset.x()) / s,
                       (widget_point.y() - base_y - self.offset.y()) / s)

    def reset_view(self):
        self.scale = 1.0
        self.offset = QPointF(0, 0)
        self.update()

    # -- interactions --------------------------------------------------------
    def wheelEvent(self, event):
        pos = event.position()
        before = self._to_logical(pos)
        factor = 1.12 if event.angleDelta().y() > 0 else 1 / 1.12
        self.scale = max(0.45, min(3.0, self.scale * factor))
        s = self.scale * self._fit_scale()
        base_x = (self.width() - self.VW * self._fit_scale()) / 2
        base_y = (self.height() - self.VH * self._fit_scale()) / 2
        self.offset = QPointF(pos.x() - base_x - before.x() * s, pos.y() - base_y - before.y() * s)
        self.update()
        event.accept()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start = event.position()
            self._drag_offset = QPointF(self.offset)
            self._moved = False
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag_start is not None:
            delta = event.position() - self._drag_start
            if abs(delta.x()) + abs(delta.y()) > 4:
                self._moved = True
            self.offset = self._drag_offset + delta
            self.update()
            return
        # survol : curseur pointeur au-dessus d'un sommet
        logical = self._to_logical(event.position())
        hit = self._hit_test(logical)
        self.setCursor(Qt.CursorShape.PointingHandCursor if hit else Qt.CursorShape.OpenHandCursor)
        self.setToolTip(hit or "Glisser pour déplacer, molette pour zoomer, cliquer un arrêt pour ses détails")
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._drag_start is not None:
            was_moved = self._moved
            self._drag_start = None
            self.setCursor(Qt.CursorShape.OpenHandCursor)
            if not was_moved:
                hit = self._hit_test(self._to_logical(event.position()))
                if hit is not None:
                    self.selected = hit
                    self.update()
                    if self.on_node_selected is not None:
                        self.on_node_selected(hit)
        super().mouseReleaseEvent(event)

    def _hit_test(self, logical):
        best, best_d = None, 26.0
        for name, point in self._positions().items():
            dist = ((point.x() - logical.x()) ** 2 + (point.y() - logical.y()) ** 2) ** 0.5
            if dist < best_d:
                best, best_d = name, dist
        return best

    # -- dessin ----------------------------------------------------------------
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        fit = self._fit_scale()
        base_x = (self.width() - self.VW * fit) / 2
        base_y = (self.height() - self.VH * fit) / 2
        painter.translate(base_x + self.offset.x(), base_y + self.offset.y())
        painter.scale(self.scale * fit, self.scale * fit)
        graph = self.controller.graph
        pos = self._positions()
        path_edges = set(zip(self.highlight, self.highlight[1:]))
        import math
        for u, edges in graph.adj.items():
            for v, w in edges:
                if u not in pos or v not in pos:
                    continue
                on_path = (u, v) in path_edges
                pen = QPen(QColor(COLORS["primary"] if on_path else COLORS["border"]))
                pen.setWidth(4 if on_path else 1)
                painter.setPen(pen)
                painter.drawLine(pos[u], pos[v])
                if on_path:
                    # fleche directionnelle : pointe vers v, avant le cercle d'arrivee
                    dx, dy = pos[v].x() - pos[u].x(), pos[v].y() - pos[u].y()
                    norm = (dx * dx + dy * dy) ** 0.5 or 1.0
                    ux, uy = dx / norm, dy / norm
                    tip = QPointF(pos[v].x() - ux * 20, pos[v].y() - uy * 20)
                    base = QPointF(tip.x() - ux * 13, tip.y() - uy * 13)
                    perp = QPointF(-uy * 6, ux * 6)
                    from PyQt6.QtGui import QPolygonF
                    painter.setBrush(QColor(COLORS["primary"]))
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.drawPolygon(QPolygonF([tip, base + perp, base - perp]))
                    painter.setBrush(Qt.BrushStyle.NoBrush)
                    mid = QPointF((pos[u].x() + pos[v].x()) / 2, (pos[u].y() + pos[v].y()) / 2)
                    painter.setPen(QColor(COLORS["muted"]))
                    painter.setFont(QFont("Noto Sans", 8))
                    painter.drawText(int(mid.x()) - 10, int(mid.y()) - 5, str(w))
        bfs_rank = {name: i + 1 for i, name in enumerate(self.bfs_order)}
        center = QPointF(self.VW / 2, self.VH / 2)
        for stop, point in pos.items():
            if stop == self.selected:
                fill, ring, width = COLORS["primary"], COLORS["text"], 3
            elif stop == self.start:
                fill, ring, width = COLORS["success_bg"], COLORS["success"], 2
            elif stop == self.goal:
                fill, ring, width = COLORS["danger_bg"], COLORS["danger"], 2
            elif stop in self.highlight:
                fill, ring, width = COLORS["simulation_bg"], COLORS["simulation"], 2
            else:
                fill, ring, width = COLORS["surface"], COLORS["primary"], 2
            painter.setBrush(QColor(fill))
            painter.setPen(QPen(QColor(ring), width))
            painter.drawEllipse(point, 15, 15)
            painter.setPen(QColor(COLORS["text"]))
            painter.setFont(QFont("Noto Sans", 7))
            if stop in bfs_rank:
                painter.drawText(int(point.x()) - 14, int(point.y()) - 20, 28, 12,
                                 Qt.AlignmentFlag.AlignCenter, f"#{bfs_rank[stop]}")
            # etiquette vers l'exterieur, bornée dans le repere logique
            vx, vy = point.x() - center.x(), point.y() - center.y()
            norm = (vx * vx + vy * vy) ** 0.5 or 1.0
            lx = max(42, min(self.VW - 42, point.x() + vx / norm * 36))
            ly = max(14, min(self.VH - 8, point.y() + vy / norm * 36))
            painter.setFont(QFont("Bricolage Grotesque", 7, QFont.Weight.Bold))
            label = stop.split()[0] if len(stop) > 14 else stop
            painter.drawText(int(lx) - 38, int(ly) - 7, 76, 14, Qt.AlignmentFlag.AlignCenter, label[:18])
        painter.end()

class Window(QMainWindow):
    def __init__(self, controller=None):
        super().__init__()
        self.controller = controller or GraphController()
        self.theme_mode = os.environ.get("UTAS_THEME", "light")
        COLORS.clear(); COLORS.update(THEMES[self.theme_mode])
        self.setWindowTitle("Yui V2 : Network Intelligence")
        self.resize(1180, 800)
        self.setMinimumSize(980, 640)
        self.setStyleSheet(qss_for(self.theme_mode))
        self._sections = {}
        self.build()

    # ------------------------------------------------------------------ shell
    def build(self):
        root = QWidget(); self.setCentralWidget(root)
        outer = QHBoxLayout(root); outer.setContentsMargins(0, 0, 0, 0); outer.setSpacing(0)
        side = QFrame(); side.setObjectName("sidebar"); side.setFixedWidth(240)
        sl = QVBoxLayout(side); sl.setContentsMargins(22, 24, 16, 20); sl.setSpacing(5)
        brand = QLabel("YUI V2\nNETWORK INTELLIGENCE")
        brand.setStyleSheet("background:transparent;color:#F1F5F9;font-size:15px;font-weight:800;padding-bottom:22px;")
        sl.addWidget(brand)
        tag = QLabel("ALGORITHMIQUE RÉSEAU")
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

    def _section(self, idx, title, subtitle):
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

    # ------------------------------------------------------------------ page
    def render(self, start=None, goal=None):
        counts = self.controller.counts()
        stops = counts["stops"]
        self._start_combo_value = start or ("Analakely" if "Analakely" in stops else stops[0])
        self._goal_combo_value = goal or ("Ivandry" if "Ivandry" in stops else stops[-1])
        path_info = self.controller.path_segments(self._start_combo_value, self._goal_combo_value)
        bfs = self.controller.bfs(self._start_combo_value)
        dfs = self.controller.dfs(self._start_combo_value)
        greedy = self.controller.greedy()
        self._last_path = path_info

        top = QHBoxLayout(); top.addStretch()
        theme = QPushButton("Mode sombre" if self.theme_mode == "light" else "Mode clair")
        theme.setObjectName("iconButton"); theme.setIcon(QIcon(icon_file("yui-theme.svg")))
        theme.clicked.connect(self.toggle_theme); top.addWidget(theme)
        self.layout.addLayout(top)
        title = QLabel("Graphe du réseau et itinéraires")
        title.setStyleSheet("font-size:27px;font-weight:800;"); self.layout.addWidget(title)
        self.layout.addWidget(lab(
            "Dataset de référence V2 : arrêts réels d'Antananarivo, tronçons avec distance et qualité de route, "
            "poids = temps de parcours estimé. Les trajets du glouton viennent de la base V1 (MySQL).",
            f'color:{COLORS["muted"]};'))

        # KPI réels depuis le graphe construit en base
        grid = QGridLayout(); grid.setSpacing(12)
        path_text = f"{path_info['cost']} min" if path_info["reachable"] else "inaccessible"
        for i, card in enumerate([
            self._metric("Sommets V", counts["vertices"], "arrêts du dataset de référence"),
            self._metric("Arêtes E", counts["edges"], "connexions orientées"),
            self._metric("Itinéraire choisi", path_text, f"{self._start_combo_value} → {self._goal_combo_value}"),
            self._metric("Atteignables", f"{len(bfs)} / {counts['vertices']}", f"depuis {self._start_combo_value}"),
        ]):
            grid.addWidget(card, 0, i)
        self.layout.addLayout(grid)

        # section graphe : selecteurs + dessin
        card, box = self._section(1, "Graphe du réseau", "Choisissez départ et destination, puis recalculez : le chemin Dijkstra se surligne.")
        controls = QHBoxLayout()
        self.start_combo = QComboBox(); self.start_combo.addItems(stops); self.start_combo.setCurrentText(self._start_combo_value)
        self.goal_combo = QComboBox(); self.goal_combo.addItems(stops); self.goal_combo.setCurrentText(self._goal_combo_value)
        calc = QPushButton("Calculer l'itinéraire"); calc.setObjectName("primary")
        calc.clicked.connect(lambda: self._recompute())
        controls.addWidget(lab("Départ")); controls.addWidget(self.start_combo)
        controls.addWidget(lab("Destination")); controls.addWidget(self.goal_combo)
        recenter = QPushButton("Recentrer"); recenter.setObjectName("secondary")
        recenter.clicked.connect(lambda: self.canvas.reset_view())
        controls.addWidget(calc); controls.addWidget(recenter); controls.addStretch()
        box.addLayout(controls)
        graph_row = QHBoxLayout()
        self.canvas = GraphCanvas(self.controller, on_node_selected=self._show_node_details)
        self.canvas.start = self._start_combo_value; self.canvas.goal = self._goal_combo_value
        self.canvas.highlight = path_info["path"]; self.canvas.bfs_order = bfs
        if getattr(self, '_selected_node', None) in self.controller.graph.adj:
            self.canvas.selected = self._selected_node
        graph_row.addWidget(self.canvas, 3)
        details_frame = QFrame(); details_frame.setObjectName('metric')
        details_box = QVBoxLayout(details_frame)
        self._node_title = QLabel("Détails de l'arrêt")
        self._node_title.setStyleSheet('font-size:15px;font-weight:800;')
        details_box.addWidget(self._node_title)
        details_box.addWidget(lab("Cliquez un sommet du graphe pour voir ses détails.", f'color:{COLORS["muted"]};'))
        self._node_labels = {}
        for key, label in [("zone", "Zone"), ("coords", "Coordonnées"), ("lines", "Lignes desservant"),
                           ("degrees", "Degrés (entrant → sortant)"), ("neighbors", "Voisins directs"),
                           ("bfs", "BFS depuis le départ"), ("dijkstra", "Distance Dijkstra depuis le départ")]:
            value_label = QLabel("—"); value_label.setWordWrap(True)
            caption = QLabel(label.upper()); caption.setStyleSheet(f'color:{COLORS["muted"]};font-size:10px;font-weight:700;')
            details_box.addWidget(caption); details_box.addWidget(value_label)
            self._node_labels[key] = value_label
        details_box.addStretch()
        graph_row.addWidget(details_frame, 2)
        box.addLayout(graph_row)
        self._show_node_details(getattr(self, '_selected_node', None) or self._start_combo_value)
        self.layout.addWidget(card)
        self._sections[0] = self._sections.get(0, card)

        # section parcours : tableaux classes (rang BFS avec niveau, rang DFS)
        card2, box2 = self._section(2, "Parcours BFS / DFS",
                                     f"Depuis {self._start_combo_value} : le niveau BFS est le nombre de tronçons depuis le départ.")
        levels = self.controller.bfs_levels(self._start_combo_value)
        def _ranked_table(title, rows):
            box2.addWidget(lab(title))
            table = QTableWidget(len(rows), 3)
            table.setHorizontalHeaderLabels(["Rang", "Arrêt", "Tronçons depuis le départ"])
            table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
            table.verticalHeader().setVisible(False)
            table.setFixedHeight(min(320, 44 + len(rows) * 27))
            for r, (rank, name, level) in enumerate(rows):
                for c, val in enumerate([rank, name, level]):
                    item = QTableWidgetItem(str(val)); item.setToolTip(str(val)); table.setItem(r, c, item)
            box2.addWidget(table)
            return table
        _ranked_table(f"BFS (largeur) — O(V + E) — {len(bfs)} sommet(s) visité(s) sur {counts['vertices']}",
                      [(i + 1, name, levels.get(name, "—")) for i, name in enumerate(bfs)])
        _ranked_table(f"DFS (profondeur) — O(V + E) — {len(dfs)} sommet(s) visité(s)",
                      [(i + 1, name, "—") for i, name in enumerate(dfs)])
        self.layout.addWidget(card2)

        # section itineraire
        card3, box3 = self._section(3, "Itinéraire Dijkstra (tas binaire)", "")
        if path_info["reachable"]:
            box3.addWidget(lab(" → ".join(path_info["path"])))
            box3.addWidget(lab(f"Coût total : {path_info['cost']} min · Distance : {path_info.get('distance_km', 0)} km",
                               f'color:{COLORS["primary"]};font-weight:700;'))
            seg_table = QTableWidget(len(path_info["segments"]), 5)
            seg_table.setHorizontalHeaderLabels(["Tronçon", "Ligne", "Distance (km)", "Qualité de route", "Poids (min)"])
            seg_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
            for _c in (1, 2, 3, 4):
                seg_table.horizontalHeader().setSectionResizeMode(_c, QHeaderView.ResizeMode.ResizeToContents)
            seg_table.setColumnWidth(0, 280)
            seg_table.verticalHeader().setVisible(False)
            seg_table.setFixedHeight(min(300, 44 + len(path_info["segments"]) * 27))
            for r, seg in enumerate(path_info["segments"]):
                vals = [f"{seg['from']} → {seg['to']}", seg["line"], seg["distance_km"], seg["quality"], seg["weight"]]
                for c, val in enumerate(vals):
                    item = QTableWidgetItem(str(val)); item.setToolTip(str(val)); seg_table.setItem(r, c, item)
            box3.addWidget(seg_table)
            box3.addWidget(lab("Poids = distance / vitesse selon la qualité : bonne 28 km/h, moyenne 18 km/h, mauvaise 10 km/h."))
        else:
            box3.addWidget(lab(f"Aucun chemin orienté de {self._start_combo_value} vers {self._goal_combo_value}."))
        self.layout.addWidget(card3)

        # section optimisation gloutonne sur trajets reels
        card4, box4 = self._section(4, "Optimisation gloutonne des trajets réels",
                                     "Tri par début, véhicule affectable le moins chargé parmi ceux libres ; les conflits sont listés, jamais fatals.")
        box4.addWidget(lab(f"Trajets : {greedy['trips_total']} · Véhicules affectables : {greedy['vehicles_used']} sur {greedy['vehicles_total']}"))
        box4.addWidget(lab(f"Conflits détectés : {greedy['conflict_count']}"
                           + (f" (trajets {greedy['conflicts']})" if greedy["conflicts"] else "")))
        table = QTableWidget(len(greedy["assignments"]), 4)
        table.setHorizontalHeaderLabels(["Véhicule", "Trajets affectés", "Minutes occupées", "Trajets (ids)"])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.verticalHeader().setVisible(False)
        table.setFixedHeight(min(340, 44 + len(greedy["assignments"]) * 28))
        for r, (reg, ids) in enumerate(sorted(greedy["assignments"].items())):
            for c, val in enumerate([reg, len(ids), greedy["busy_minutes"].get(reg, 0), ", ".join(map(str, ids))]):
                item = QTableWidgetItem(str(val)); item.setToolTip(str(val)); table.setItem(r, c, item)
        from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as _FC
        from matplotlib.figure import Figure as _Fig
        _fig = _Fig(figsize=(6.5, max(1.8, 0.32 * len(greedy["busy_minutes"]) + 0.8)), facecolor=COLORS["surface"])
        _ax = _fig.add_subplot(111); _ax.set_facecolor(COLORS["surface"])
        _busy = sorted(greedy["busy_minutes"].items(), key=lambda kv: kv[1])
        if _busy:
            _ax.barh([k for k, _v in _busy], [v for _k, v in _busy], color=COLORS["primary"], height=0.55)
            _ax.invert_yaxis(); _ax.set_xlabel("minutes occupées", fontsize=8)
            for _sp in ("top", "right", "left"):
                _ax.spines[_sp].set_visible(False)
            _ax.tick_params(colors=COLORS["muted"], labelsize=8, length=0)
            _ax.grid(axis="x", color=COLORS["grid"], linewidth=0.8); _ax.set_axisbelow(True)
        _fig.subplots_adjust(left=0.16, right=0.97, bottom=0.16, top=0.96)
        box4.addWidget(_FC(_fig))
        box4.addWidget(table)
        box4.addWidget(lab("Limite connue : l'affectation gloutonne n'est pas garantie optimale (tri par début)."))
        self.layout.addWidget(card4)

        effect = QGraphicsOpacityEffect(self.content); self.content.setGraphicsEffect(effect)
        self.fade = QPropertyAnimation(effect, b"opacity", self)
        self.fade.setDuration(180); self.fade.setStartValue(0.0); self.fade.setEndValue(1.0)
        self.fade.finished.connect(lambda: self.content.setGraphicsEffect(None))
        self.fade.start()

    def _recompute(self):
        start = self.start_combo.currentText(); goal = self.goal_combo.currentText()
        # vide le contenu puis reconstruit avec le nouveau couple (miroir recharge en base)
        while self.layout.count():
            item = self.layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self._clear(item.layout())
        self.controller.rebuild()
        self.render(start, goal)

    def _clear(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self._clear(item.layout()); item.layout().deleteLater()

    def _show_node_details(self, name):
        """Affiche le detail d'un sommet clique (panneau a cote du graphe)."""
        self._selected_node = name
        if hasattr(self, 'canvas'):
            self.canvas.selected = name
            self.canvas.update()
        if not hasattr(self, '_node_labels') or name is None:
            return
        try:
            d = self.controller.node_details(name, self._start_combo_value)
        except ValueError as exc:
            self._node_title.setText(str(exc)); return
        self._node_title.setText(name)
        self._node_labels["zone"].setText(d["zone"])
        self._node_labels["coords"].setText(f"{d['lat']:.3f}, {d['lon']:.3f}")
        self._node_labels["lines"].setText(" · ".join(d["serving_lines"]) or "Aucune")
        self._node_labels["degrees"].setText(f"{d['degree_in']} → {d['degree_out']}")
        self._node_labels["neighbors"].setText(", ".join(d["neighbors"]) or "Aucun (puits)")
        level = d.get("bfs_level"); rank = d.get("bfs_rank")
        self._node_labels["bfs"].setText(
            f"Niveau {level} · rang {rank}" if level is not None else "Inatteignable depuis le départ")
        cost = d.get("dijkstra_cost")
        self._node_labels["dijkstra"].setText(f"{cost} min" if cost is not None else "Inatteignable")

    def toggle_theme(self):
        self.theme_mode = "dark" if self.theme_mode == "light" else "light"
        COLORS.clear(); COLORS.update(THEMES[self.theme_mode])
        self.setStyleSheet(qss_for(self.theme_mode))
        if hasattr(self, "canvas"):
            self.canvas.update()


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
