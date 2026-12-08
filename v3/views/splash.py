from __future__ import annotations

from typing import Callable

from PyQt6.QtCore import QEasingCurve, QPropertyAnimation, QTimer, Qt, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QApplication, QDialog, QGraphicsOpacityEffect, QLabel, QProgressBar, QPushButton, QVBoxLayout

from .theme import THEMES


class SplashScreen(QDialog):
    """Splash Yui non bloquant, réutilisable pour les variantes V1/V2/V3."""

    ready = pyqtSignal(object)

    def __init__(self, mode: str = "light", parent=None):
        super().__init__(parent)
        self.mode = mode if mode in THEMES else "light"
        self.colors = THEMES[self.mode]
        self.setObjectName("yuiSplash")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(520, 300)
        self._build()
        self._fade = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self._fade)
        self._fade.setOpacity(0.0)
        self._intro = QPropertyAnimation(self._fade, b"opacity", self)
        self._intro.setDuration(260)
        self._intro.setStartValue(0.0)
        self._intro.setEndValue(1.0)
        self._intro.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._intro.start()

    def _build(self):
        c = self.colors
        self.setStyleSheet(
            f"""
            QDialog#yuiSplash {{ background: {c['bg']}; border: 1px solid {c['border']}; }}
            QLabel {{ background: transparent; color: {c['text']}; }}
            QLabel#brand {{ color: {c['text']}; font-family: 'Anton'; font-size: 58px; letter-spacing: 4px; }}
            QLabel#subtitle {{ color: {c['primary']}; font-size: 11px; font-weight: 700; letter-spacing: 2px; }}
            QLabel#status {{ color: {c['muted']}; font-size: 12px; }}
            QProgressBar {{ background: {c['surface_alt']}; border: 0; height: 3px; text-align: left; }}
            QProgressBar::chunk {{ background: {c['primary']}; }}
            """
        )
        outer = QVBoxLayout(self)
        outer.setContentsMargins(52, 44, 52, 42)
        outer.setSpacing(0)
        outer.addStretch(1)
        self.brand = QLabel("YUI")
        self.brand.setObjectName("brand")
        self.brand.setAlignment(Qt.AlignmentFlag.AlignCenter)
        outer.addWidget(self.brand)
        self.subtitle = QLabel("URBAN TRAFFIC ANALYSER")
        self.subtitle.setObjectName("subtitle")
        self.subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        outer.addWidget(self.subtitle)
        outer.addSpacing(34)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        outer.addWidget(self.progress)
        outer.addSpacing(13)
        self.status = QLabel("Initialisation de l’application…")
        self.status.setObjectName("status")
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status.setWordWrap(True)
        outer.addWidget(self.status)
        outer.addSpacing(10)
        self.close_button = QPushButton("Fermer")
        self.close_button.clicked.connect(QApplication.quit)
        self.close_button.setVisible(False)
        outer.addWidget(self.close_button)
        outer.addStretch(1)

    def set_stage(self, value: int, message: str):
        self.progress.setValue(max(0, min(100, value)))
        self.status.setText(message)

    def start_initialization(self, factory: Callable[[], object]):
        """Exécute les étapes sans sleep et crée la fenêtre pendant que le splash reste visible."""
        self._factory = factory
        self.set_stage(12, "Initialisation de l’application…")
        QTimer.singleShot(80, self._load_fonts)

    def _load_fonts(self):
        from .theme import load_fonts
        load_fonts()
        self.set_stage(32, "Chargement des polices et du thème…")
        QTimer.singleShot(70, self._create_window)

    def _create_window(self):
        self.set_stage(68, "Chargement des données de transport…")
        try:
            window = self._factory()
        except Exception as exc:  # keep the splash from failing silently - and never leave it stuck on screen
            self.status.setText(f"Impossible de démarrer l’application : {exc}")
            self.status.setStyleSheet(f"color: {self.colors['danger']}; font-size: 12px;")
            self.progress.setValue(100)
            self.close_button.setVisible(True)
            QTimer.singleShot(8000, QApplication.quit)
            return
        self.set_stage(88, "Préparation du tableau de bord…")
        QTimer.singleShot(110, lambda: self._finish(window))

    def _finish(self, window):
        self.set_stage(100, "Prêt")
        window.show()
        self._outro = QPropertyAnimation(self._fade, b"opacity", self)
        self._outro.setDuration(220)
        self._outro.setStartValue(1.0)
        self._outro.setEndValue(0.0)
        self._outro.setEasingCurve(QEasingCurve.Type.InCubic)
        self._outro.finished.connect(lambda: (self.close(), self.deleteLater()))
        self._outro.start()
        self.ready.emit(window)
