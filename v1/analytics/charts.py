"""Graphiques Matplotlib de la V1, habillés avec la palette du thème.

Chaque fonction `canvas_*` retourne un FigureCanvas prêt à être inséré
dans une page. Les données viennent du repository (ou des agrégats pandas
de la page Analyse) : aucun calcul métier ne vit ici, seulement la forme.
"""

from collections import defaultdict

import matplotlib.patches as patches
import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure
from matplotlib.path import Path
from matplotlib.patches import PathPatch
from PyQt6.QtCore import QSize
from PyQt6.QtWidgets import QSizePolicy

from ..views.theme import COLORS, SERIES_COLORS


def _base(fig, ax):
    fig.patch.set_facecolor(COLORS["surface"])
    ax.set_facecolor(COLORS["surface"])
    ax.grid(axis="y", color=COLORS["grid"], linewidth=0.8)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(COLORS["border"])
    ax.tick_params(
        axis="both", colors=COLORS["muted"], labelsize=8, length=0
    )


def _canvas(fig):
    canvas = FigureCanvas(fig)
    width_in, height_in = fig.get_size_inches()
    canvas.setMinimumSize(
        QSize(
            min(880, max(280, int(width_in * 92))),
            min(560, max(150, int(height_in * 92))),
        )
    )
    canvas.setSizePolicy(
        QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
    )
    return canvas


def _hsize(n_categories):
    """Taille (pouces) d'un graphique à barres horizontales selon le nombre de catégories."""
    return (5.2, min(6.0, max(2.2, 0.55 + 0.32 * n_categories)))


def _rounded_top_bar(ax, center, height, width, color):
    """Barre verticale fine avec seulement les deux coins supérieurs arrondis."""
    x0, x1 = center - width / 2, center + width / 2
    y0, y1 = 0, max(0.0, height)
    radius = min(width * 0.24, max(y1 * 0.06, 0.06))
    k = 0.5522848  # Facteur de contrôle d'un arc de cercle en courbe de Bézier.
    vertices = [
        (x0, y0), (x1, y0),
        (x1, y1 - radius),
        (x1, y1 - radius + k * radius),
        (x1 - radius + k * radius, y1),
        (x1 - radius, y1),
        (x0 + radius, y1),
        (x0 + radius - k * radius, y1),
        (x0, y1 - radius + k * radius),
        (x0, y1 - radius),
        (x0, y0), (x0, y0),
    ]
    codes = [
        Path.MOVETO, Path.LINETO, Path.LINETO,
        Path.CURVE4, Path.CURVE4, Path.CURVE4,
        Path.LINETO,
        Path.CURVE4, Path.CURVE4, Path.CURVE4,
        Path.LINETO, Path.CLOSEPOLY,
    ]
    patch = PathPatch(
        Path(vertices, codes), facecolor=color, edgecolor="none", antialiased=True
    )
    ax.add_patch(patch)
    return patch


def _rounded_right_bar(ax, center, value, height, color):
    """Barre horizontale dont les deux coins de sortie sont légèrement arrondis."""
    x0, x1 = 0, max(0.0, value)
    y0, y1 = center - height / 2, center + height / 2
    radius = min(height * 0.28, max(x1 * 0.04, 0.04))
    k = 0.5522848
    vertices = [
        (x0, y0),
        (x1 - radius, y0),
        (x1 - radius + k * radius, y0),
        (x1, y0 + radius - k * radius),
        (x1, y0 + radius),
        (x1, y1 - radius),
        (x1 - radius + k * radius, y1),
        (x1 - radius, y1),
        (x0, y1),
        (x0, y0),
    ]
    codes = [
        Path.MOVETO, Path.LINETO, Path.CURVE4, Path.CURVE4, Path.CURVE4,
        Path.LINETO, Path.CURVE4, Path.CURVE4, Path.LINETO, Path.CLOSEPOLY,
    ]
    patch = PathPatch(
        Path(vertices, codes), facecolor=color, edgecolor="none", antialiased=True
    )
    ax.add_patch(patch)
    return patch


def _sorted_items(by_value):
    """Tri croissant des valeurs (meilleur en premier, affiché en haut après inversion)."""
    return sorted(by_value.items(), key=lambda kv: kv[1])


def canvas_for_dashboard(repo=None, trips=None):
    """Retard moyen à l'arrivée par ligne : calculé depuis les trajets (MySQL via le repository)."""
    by_line = repo.delay_by_line(trips) if repo is not None else {}
    labels = list(by_line.keys()) or ["—"]
    values = [float(v) for v in by_line.values()] or [0.0]
    positions = list(range(len(labels)))

    fig = Figure(
        figsize=(min(10.0, max(4.8, 0.55 * len(labels) + 1.2)), 2.0),
        facecolor=COLORS["surface"],
    )
    ax = fig.add_subplot(111)
    _base(fig, ax)
    for i, (x, v) in enumerate(zip(positions, values)):
        _rounded_top_bar(ax, x, v, 0.62, SERIES_COLORS[i % len(SERIES_COLORS)])
    ax.set_xticks(positions, labels)
    ax.set_xlim(-0.5, len(labels) - 0.5)
    ax.set_ylim(0, max(values + [1]) * 1.18)
    ax.set_ylabel("minutes", fontsize=8, color=COLORS["muted"])
    if len(labels) > 8:
        ax.tick_params(axis="x", labelsize=8, rotation=30)
        for lbl in ax.get_xticklabels():
            lbl.set_ha("right")
    for x, v in zip(positions, values):
        ax.text(x, v + 0.4, f"{v:.1f}", ha="center", fontsize=8,
                color=COLORS["text"])
    fig.subplots_adjust(left=0.12, right=0.98, bottom=0.22, top=0.96)
    return _canvas(fig)


def canvas_for_timeline(repo=None, trips=None):
    """Retard moyen à l'arrivée par jour de départ prévu : calculé depuis les trajets."""
    source = trips if trips is not None else (repo.trips if repo is not None else [])
    grouped = defaultdict(list)
    for trip in source:
        if trip.status == "realise" and trip.actual_start and trip.actual_end:
            delay = (trip.actual_end - trip.planned_end).total_seconds() / 60
            grouped[trip.planned_start.date()].append(delay)

    days = sorted(grouped)
    labels = [d.strftime("%d/%m") for d in days]
    values = [sum(grouped[d]) / len(grouped[d]) for d in days] or [0]

    fig = Figure(
        figsize=(min(10.0, max(5.0, 0.5 * len(days) + 2.0)), 2.0),
        facecolor=COLORS["surface"],
    )
    ax = fig.add_subplot(111)
    _base(fig, ax)
    if len(days) > 10:
        ax.tick_params(axis="x", rotation=30)
    ax.plot(labels, values, color=SERIES_COLORS[0], linewidth=2,
            label="Retard moyen (historique)")
    ax.set_ylabel("minutes", fontsize=8, color=COLORS["muted"])
    legend = ax.legend(loc="upper left", bbox_to_anchor=(0, 1.02), ncol=2,
                       frameon=False, fontsize=8)
    for text in legend.get_texts():
        text.set_color(COLORS["text"])
    fig.subplots_adjust(left=0.12, right=0.98, bottom=0.22, top=0.86)
    return _canvas(fig)


def canvas_for_status_donut(repo, trips=None):
    fig = Figure(figsize=(3.6, 1.85), facecolor=COLORS["surface"])
    ax = fig.add_subplot(111)
    ax.set_facecolor(COLORS["surface"])
    source = trips if trips is not None else repo.trips
    counts = {
        "Réalisés": sum(t.status == "realise" for t in source),
        "Planifiés": sum(t.status == "planifie" for t in source),
        "Annulés": sum(t.status == "annule" for t in source),
    }
    values = list(counts.values())
    colors = [COLORS["success"], COLORS["primary"], COLORS["warning"]]
    wedges, _ = ax.pie(
        values, colors=colors, startangle=90,
        wedgeprops={"width": 0.38, "edgecolor": COLORS["surface"]},
    )
    ax.text(0, 0, f"{sum(values)}\ntrajets", ha="center", va="center",
            fontsize=11, fontweight="bold", color=COLORS["text"])
    legend = ax.legend(
        wedges, [f"{label}  {value}" for label, value in counts.items()],
        loc="center left", bbox_to_anchor=(0.93, 0.5), frameon=False, fontsize=8,
    )
    for text in legend.get_texts():
        text.set_color(COLORS["text"])
    fig.subplots_adjust(left=0.02, right=0.98, bottom=0.04, top=0.96)
    return _canvas(fig)


def canvas_for_incident_severity(repo, incidents=None):
    fig = Figure(figsize=(3.6, 1.85), facecolor=COLORS["surface"])
    ax = fig.add_subplot(111)
    _base(fig, ax)
    source = incidents if incidents is not None else repo.incidents
    counts = [
        sum(i.severity == s for i in source)
        for s in ("faible", "moyen", "eleve")
    ]
    labels = ["Faible", "Moyenne", "Élevée"]
    colors = [COLORS["info"], COLORS["warning"], COLORS["danger"]]
    positions = list(range(len(labels)))
    for y, v, color in zip(positions, counts, colors):
        _rounded_right_bar(ax, y, v, 0.48, color)
    ax.set_yticks(positions, labels)
    ax.set_xlim(0, max(counts) * 1.18 if counts else 1)
    ax.set_xlabel("nombre", fontsize=8, color=COLORS["muted"])
    ax.invert_yaxis()
    ax.grid(axis="x", color=COLORS["grid"], linewidth=0.8)
    ax.grid(axis="y", visible=False)
    for y, v in zip(positions, counts):
        ax.text(v + 0.05, y, str(v), va="center", fontsize=8,
                color=COLORS["text"])
    fig.subplots_adjust(left=0.18, right=0.98, bottom=0.22, top=0.96)
    return _canvas(fig)


def canvas_delay_by_line(by_line, threshold=10, code_to_id=None, on_pick_line=None):
    """Barres horizontales du retard moyen par ligne, triées, seuil en pointillés.

    Vert si sous le seuil, rouge au-dessus. Si on_pick_line est fourni, un clic
    sur une barre appelle on_pick_line(line_id) (drill-down vers les trajets).
    """
    items = _sorted_items(by_line)
    fig = Figure(figsize=_hsize(len(items)), facecolor=COLORS["surface"])
    ax = fig.add_subplot(111)
    _base(fig, ax)
    if not items:
        ax.text(0.5, 0.5, "Aucun trajet evaluable", ha="center",
                color=COLORS["muted"])
        ax.axis("off")
        fig.subplots_adjust(left=0.05, right=0.98, bottom=0.08, top=0.95)
        return _canvas(fig)

    values = [float(v) for _, v in items]
    for code, value in items:
        if value <= threshold:
            color = COLORS["success"]
        elif value <= threshold * 1.5:
            color = COLORS["warning"]
        else:
            color = COLORS["danger"]
        container = ax.barh([code], [value], color=color, height=0.55)
        if on_pick_line is not None and code_to_id:
            container.gid = str(code_to_id.get(code, ""))
            for patch in container.patches:
                patch.gid = container.gid
                patch.set_picker(True)

    ax.axvline(threshold, color=COLORS["simulation"], ls="--", lw=1.6)
    for i, value in enumerate(values):
        ax.text(value + 0.4, i, f"{value:.1f}".replace(".", ","), va="center",
                fontsize=9, fontweight="bold", color=COLORS["text"])
    ax.set_xlim(0, max(values + [threshold]) * 1.25)
    ax.invert_yaxis()
    ax.set_xlabel("minutes", fontsize=8, color=COLORS["muted"])
    ax.grid(axis="x", color=COLORS["grid"], linewidth=0.8)
    ax.grid(axis="y", visible=False)
    fig.subplots_adjust(left=0.14, right=0.97, bottom=0.18, top=0.94)

    canvas = _canvas(fig)
    if on_pick_line is not None and code_to_id:
        def _pick(event):
            candidates = [event.artist]
            candidates += list(getattr(event.artist, "patches", []) or [])
            container = getattr(event.artist, "container", None)
            if container is not None:
                candidates.append(container)
            gid = ""
            for cand in candidates:
                gid = getattr(cand, "gid", "") or gid
            try:
                line_id = int(gid)
            except (TypeError, ValueError):
                return
            on_pick_line(line_id)

        canvas.mpl_connect("pick_event", _pick)
    return canvas


def canvas_delay_by_vehicle(by_vehicle):
    """Barres horizontales du retard moyen par véhicule, triées (négatif = en avance)."""
    items = _sorted_items(by_vehicle)
    fig = Figure(figsize=_hsize(len(items)), facecolor=COLORS["surface"])
    ax = fig.add_subplot(111)
    _base(fig, ax)
    if not items:
        ax.text(0.5, 0.5, "Aucun trajet evaluable", ha="center",
                color=COLORS["muted"])
        ax.axis("off")
        fig.subplots_adjust(left=0.05, right=0.98, bottom=0.08, top=0.95)
        return _canvas(fig)

    for registration, value in items:
        if value > 25:
            color = COLORS["danger"]
        elif value > 10:
            color = COLORS["warning"]
        else:
            color = COLORS["success"]
        ax.barh([registration], [value], color=color, height=0.55)

    ax.axvline(0, color=COLORS["muted"], lw=1.1)
    for i, (_reg, value) in enumerate(items):
        x = value + (0.7 if value >= 0 else -0.7)
        ax.text(x, i, f"{value:.1f}".replace(".", ","), va="center",
                ha="left" if value >= 0 else "right",
                fontsize=9, fontweight="bold", color=COLORS["text"])
    all_values = [v for _, v in items]
    ax.set_xlim(min(all_values + [0]) - 6, max(all_values + [0]) * 1.2 + 3)
    ax.invert_yaxis()
    ax.set_xlabel("minutes", fontsize=8, color=COLORS["muted"])
    ax.grid(axis="x", color=COLORS["grid"], linewidth=0.8)
    ax.grid(axis="y", visible=False)
    fig.subplots_adjust(left=0.16, right=0.97, bottom=0.18, top=0.94)
    return _canvas(fig)


def canvas_heatmap_line_hour(heatmap):
    """Heatmap ligne x tranche horaire : retard moyen par cellule (pandas pivot_table)."""
    index = heatmap.get("index", [])
    columns = heatmap.get("columns", [])
    values = heatmap.get("values", [])

    fig = Figure(
        figsize=(
            min(8.0, max(4.2, 0.95 * max(1, len(columns)) + 1.2)),
            min(7.0, max(2.2, 0.5 * max(1, len(index)) + 0.9)),
        ),
        facecolor=COLORS["surface"],
    )
    ax = fig.add_subplot(111)
    ax.set_facecolor(COLORS["surface"])
    if not index or not values:
        ax.text(0.5, 0.5, "Aucune donnee evaluee", ha="center",
                color=COLORS["muted"])
        ax.axis("off")
        fig.subplots_adjust(left=0.05, right=0.98, bottom=0.08, top=0.95)
        return _canvas(fig)

    arr = np.array(
        [[np.nan if v is None else float(v) for v in row] for row in values],
        dtype=float,
    )
    cmap = LinearSegmentedColormap.from_list(
        "yui_heat",
        [COLORS["success_bg"], COLORS["warning_bg"], COLORS["danger_bg"],
         COLORS["danger"]],
    )
    ax.imshow(np.ma.masked_invalid(arr), cmap=cmap, vmin=0, vmax=35, aspect="auto")
    ax.set_xticks(range(len(columns)), columns)
    ax.set_yticks(range(len(index)), index)
    ax.tick_params(labelsize=9, colors=COLORS["muted"], length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    font_size = 10 if len(index) * len(columns) <= 32 else 8
    for r in range(arr.shape[0]):
        for c in range(arr.shape[1]):
            txt = "—" if np.isnan(arr[r, c]) else f"{arr[r, c]:.0f}"
            ax.text(c, r, txt, ha="center", va="center", fontsize=font_size,
                    fontweight="bold", color=COLORS["text"])
    fig.subplots_adjust(left=0.14, right=0.98, bottom=0.14, top=0.92)
    return _canvas(fig)


def canvas_podium_lines(by_line):
    """Petit podium du Top 3 des lignes les plus en retard : marches 2 / 1 / 3.

    Les hauteurs portent le rang (marche), les valeurs réelles sont affichées au-dessus.
    """
    fig = Figure(figsize=(5.2, 1.7), facecolor=COLORS["surface"])
    ax = fig.add_subplot(111)
    ax.set_facecolor(COLORS["surface"])
    ax.axis("off")

    ranked = sorted(by_line.items(), key=lambda kv: kv[1], reverse=True)[:3]
    if not ranked:
        ax.text(0.5, 0.5, "Aucune ligne evaluee", ha="center",
                color=COLORS["muted"])
        fig.subplots_adjust(left=0.03, right=0.97, bottom=0.05, top=0.95)
        return _canvas(fig)

    # Ordre affiché : 2e à gauche, 1er au centre (plus haut), 3e à droite.
    order = []
    if len(ranked) >= 2:
        order.append((ranked[1], 2, 0.66, COLORS["muted"]))
    order.append((ranked[0], 1, 1.0, "#E8BD59"))
    if len(ranked) >= 3:
        order.append((ranked[2], 3, 0.42, "#B07D4F"))

    for x, ((code, value), rank, height, color) in enumerate(order):
        ax.add_patch(patches.Rectangle(
            (x - 0.38, 0), 0.76, height,
            facecolor=color, edgecolor=COLORS["border"], zorder=2,
        ))
        ax.text(x, height + 0.07, f"{code}\n{value:.1f}".replace(".", ","),
                ha="center", va="bottom", fontsize=10, fontweight="bold",
                color=COLORS["text"])
        ax.text(x, height / 2, str(rank), ha="center", va="center",
                fontsize=15, fontweight="bold", color="#1C1917", zorder=3)
    ax.set_xlim(-0.6, len(order) - 0.4)
    ax.set_ylim(0, 1.38)
    fig.subplots_adjust(left=0.03, right=0.97, bottom=0.04, top=0.96)
    return _canvas(fig)
