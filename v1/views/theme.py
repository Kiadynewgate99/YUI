"""Thème visuel de la V1 : palettes clair/sombre et feuille de style Qt.

`COLORS` est le dict mutable recopié à chaque bascule clair/sombre :
les vues et les graphiques le lisent au moment du rendu.
"""

from pathlib import Path

from PyQt6.QtGui import QFontDatabase

BASE = {
    "active": "#E8BD59",
    "primary": "#E8BD59",
    "secondary": "#A995CF",
    "success": "#52C98A",
    "warning": "#E9B84D",
    "danger": "#E47787",
    "info": "#A995CF",
    "simulation": "#A995CF",
}

THEMES = {
    "light": {
        **BASE,
        "bg": "#F7F5F2", "surface": "#FFFDFC", "surface_alt": "#F1EEE9",
        "text": "#1C1917", "muted": "#57534E", "field": "#78716C",
        "border": "#D6D3D1", "grid": "#E7E5E4",
        "sidebar": "#292524", "sidebar_text": "#F5F5F4",
        "success_bg": "#E6F7EE", "warning_bg": "#FFF4D6",
        "danger_bg": "#FDE8EC", "info_bg": "#F1ECF8", "simulation_bg": "#F1ECF8",
    },
    "dark": {
        **BASE,
        "bg": "#100F0E", "surface": "#1C1A19", "surface_alt": "#24211F",
        "text": "#F2EFEB", "muted": "#AAA39C", "field": "#77716B",
        "border": "#34302D", "grid": "#34302D",
        "sidebar": "#100F0E", "sidebar_text": "#F2EFEB",
        "success_bg": "#183528", "warning_bg": "#3A2F19",
        "danger_bg": "#3B2328", "info_bg": "#30273B", "simulation_bg": "#30273B",
    },
}

# Palette courante, mutée par MainWindow.toggle_theme().
COLORS = THEMES["light"].copy()

SERIES_COLORS = ["#E8BD59", "#A995CF", "#52C98A", "#E9B84D", "#E47787", "#AAA39C"]

_FONT_FILES = (
    "Anton-Regular.ttf",
    "BricolageGrotesque-Regular.ttf",
    "BricolageGrotesque-Bold.ttf",
    "NotoSans-Regular.ttf",
    "NotoSans-SemiBold.ttf",
    "NotoSans-Bold.ttf",
)


def load_fonts():
    root = Path(__file__).resolve().parents[2] / "assets" / "fonts"
    for name in _FONT_FILES:
        path = root / name
        if path.exists():
            QFontDatabase.addApplicationFont(str(path))


def qss_for(mode="light"):
    c = THEMES[mode]
    return f'''
    QMainWindow,QWidget{{background:{c['bg']};color:{c['text']};font-family:"Bricolage Grotesque";font-size:12px;}}
    QLabel{{background:transparent;}}
    #sidebar{{background:{c['sidebar']};}}
    #nav,#active{{border:0;text-align:left;padding:9px;border-radius:10px;font-size:12px;}}
    #nav{{background:transparent;color:{c['sidebar_text']};}}
    #nav:hover{{background:{c['surface_alt']};color:{c['text']};}}
    #active{{background:{c['surface_alt']};color:{c['active']};font-weight:700;}}
    #card{{background:{c['surface']};border:1px solid {c['border']};border-radius:14px;}}
    #metric{{background:{c['surface']};border:1px solid {c['border']};border-radius:12px;padding:10px;}}
    #primary{{background:{c['primary']};color:#1C1917;border:0;padding:8px 13px;border-radius:10px;font-family:"Bricolage Grotesque";font-weight:700;min-height:16px;}}
    #primary:hover{{background:#F0C86A;}}
    #primary:pressed{{padding-top:11px;padding-left:17px;}}
    #primary:focus,#secondary:focus,#pill:focus,#pillActive:focus,#iconButton:focus{{outline:2px solid {c['active']};outline-offset:2px;}}
    #secondary{{background:{c['surface']};color:{c['text']};border:1px solid {c['border']};padding:8px 13px;border-radius:10px;min-height:16px;}}
    #secondary:hover{{background:{c['surface_alt']};border-color:{c['primary']};}}
    #iconButton{{background:{c['surface']};color:{c['text']};border:1px solid {c['border']};padding:7px 10px;border-radius:10px;min-height:16px;}}
    #iconButton:hover{{background:{c['surface_alt']};border-color:{c['active']};}}
    #pill,#pillActive{{border:0;border-radius:9px;padding:7px 11px;font-size:11px;min-height:14px;}}
    #pill{{background:transparent;color:{c['muted']};}}
    #pill:hover{{background:{c['surface_alt']};color:{c['text']};}}
    #pillActive{{background:{c['active']};color:#1C1917;font-weight:700;}}
    #greeting{{font-family:"Bricolage Grotesque";font-size:20px;font-weight:700;}}
    #eyebrow{{color:{c['primary']};font-size:11px;font-weight:700;letter-spacing:1.2px;}}
    #pageTitle{{font-family:"Bricolage Grotesque";font-size:30px;font-weight:700;}}
    #metricValue{{font-family:"Anton";font-size:30px;letter-spacing:.3px;}}
    #subtitle{{color:{c['muted']};font-size:13px;}}
    #profile{{background:{c['surface']};border:1px solid {c['border']};border-radius:12px;padding:8px 14px;color:{c['muted']};font-size:11px;}}
    QTableWidget{{background:{c['surface']};border:1px solid {c['border']};alternate-background-color:{c['surface_alt']};border-radius:14px;gridline-color:{c['grid']};selection-background-color:{c['info_bg']};selection-color:{c['text']};}}
    QTableWidget::item{{padding:7px;}}
    QHeaderView::section{{background:{c['surface']};color:{c['muted']};border:0;border-bottom:1px solid {c['border']};padding:10px;font-size:11px;font-weight:700;}}
    QComboBox{{background:{c['surface']};border:1px solid {c['border']};border-radius:10px;padding:7px 12px;color:{c['text']};min-height:18px;}}
    QComboBox:focus{{border:2px solid {c['primary']};}}
    QToolTip{{background:{c['surface']};color:{c['text']};border:1px solid {c['border']};padding:6px;}}
    '''


QSS = qss_for("light")
