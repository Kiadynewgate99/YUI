"""Compatibilité : la connexion vit désormais dans `v1.db.connection`.

Ce module-écran conserve les anciens imports (`from v1.connection import ...`).
"""

from .db.connection import *  # noqa: F401,F403
from .db.connection import __all__
