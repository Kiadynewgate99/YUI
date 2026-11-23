"""Point d'entrée de la V1 : splash de démarrage puis fenêtre principale.

La fenêtre elle-même vit dans `v1.views.main_window` ; ce module ne fait
que la lancer. `MainWindow` est ré-exportée ici pour les imports existants
(`from v1.app import MainWindow`, tests et captures).
"""

import os
import sys

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication

from .views.main_window import MainWindow
from .views.splash import SplashScreen

__all__ = ["MainWindow", "main"]


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    mode = os.environ.get("UTAS_THEME", "light")
    splash = SplashScreen(mode)
    screen = app.primaryScreen().availableGeometry()
    splash.move(screen.center() - splash.rect().center())
    splash.show()

    def on_ready(window):
        if "--screenshot" in sys.argv:
            path = sys.argv[sys.argv.index("--screenshot") + 1]
            QTimer.singleShot(260, lambda: (window.grab().save(path), app.quit()))

    splash.ready.connect(on_ready)
    splash.start_initialization(MainWindow)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())

