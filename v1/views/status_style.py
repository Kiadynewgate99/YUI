"""Libellés d'affichage des statuts (icône, texte, couleur sémantique)."""

# statut -> (icône, libellé, clé de couleur dans theme.COLORS)
_STYLES = {
    "realise": ("✔", "Réalisé", "success"),
    "planifie": ("○", "Planifié", "info"),
    "annule": ("⊘", "Annulé", "muted"),
    "interrompu": ("✖", "Interrompu", "danger"),
    "disponible": ("✔", "Disponible", "success"),
    "en_service": ("▶", "En service", "info"),
    "maintenance": ("⚠", "Maintenance", "warning"),
    "indisponible": ("✖", "Indisponible", "danger"),
}


def status_style(status):
    return _STYLES.get(status, ("•", status, "muted"))
