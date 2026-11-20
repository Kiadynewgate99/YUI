"""Boîtes de dialogue de saisie de la V1.

Chaque dialogue valide ses champs avant `accept()` : en cas d'erreur,
le message s'affiche dans le dialogue et rien n'est transmis au contrôleur.
Le squelette commun (titre, intro, formulaire, erreur, boutons) est
construit par `_scaffold`.
"""

from PyQt6.QtCore import QDateTime
from PyQt6.QtWidgets import (
    QComboBox, QDateTimeEdit, QDialog, QDialogButtonBox, QFormLayout,
    QLabel, QLineEdit, QSpinBox, QVBoxLayout,
)

from ..model.entities import INCIDENT_TYPES, SEVERITIES, STATUSES, VEHICLE_STATUSES
from .theme import COLORS


def _error_label():
    label = QLabel()
    label.setWordWrap(True)
    label.setStyleSheet(f"color:{COLORS['danger']};")
    return label


def _scaffold(dialog, title, intro_text, minimum_width=450):
    """Prépare le dialogue ; retourne (formulaire, label d'erreur, boutons).

    Les boutons sont branchés sur `dialog._validate()` (Save) et
    `dialog.reject()` (Cancel) : chaque sous-classe ne définit que
    ses champs, sa validation et `values()`.
    """
    dialog.setWindowTitle(title)
    dialog.setMinimumWidth(minimum_width)

    layout = QVBoxLayout(dialog)
    intro = QLabel(intro_text)
    intro.setWordWrap(True)
    layout.addWidget(intro)

    form = QFormLayout()
    form.setSpacing(10)
    layout.addLayout(form)

    error = _error_label()
    layout.addWidget(error)

    buttons = QDialogButtonBox(
        QDialogButtonBox.StandardButton.Cancel
        | QDialogButtonBox.StandardButton.Save
    )
    buttons.accepted.connect(dialog._validate)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)
    return form, error, buttons


def _datetime_edit(value):
    edit = QDateTimeEdit(QDateTime(value))
    edit.setDisplayFormat("dd/MM/yyyy HH:mm")
    edit.setCalendarPopup(True)
    return edit


class LineFormDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        form, self.error, _buttons = _scaffold(
            self,
            "Créer une ligne",
            "Renseignez les informations de la nouvelle ligne. "
            "Les champs marqués sont nécessaires.",
            minimum_width=430,
        )
        self.code = QLineEdit()
        self.code.setPlaceholderText("Ex. L05")
        self.name = QLineEdit()
        self.name.setPlaceholderText("Ex. Centre : Aéroport")
        self.start = QLineEdit()
        self.start.setPlaceholderText("Point de départ")
        self.end = QLineEdit()
        self.end.setPlaceholderText("Point d’arrivée")
        for field in (self.code, self.name, self.start, self.end):
            field.setClearButtonEnabled(True)
        form.addRow("Code *", self.code)
        form.addRow("Nom *", self.name)
        form.addRow("Départ *", self.start)
        form.addRow("Arrivée *", self.end)

    def _validate(self):
        values = [
            self.code.text().strip(), self.name.text().strip(),
            self.start.text().strip(), self.end.text().strip(),
        ]
        if not all(values):
            self.error.setText("Tous les champs marqués doivent être renseignés.")
            return
        if values[2].casefold() == values[3].casefold():
            self.error.setText("Le départ et l’arrivée doivent être différents.")
            return
        self.accept()

    def values(self):
        return (
            self.code.text().strip(), self.name.text().strip(),
            self.start.text().strip(), self.end.text().strip(),
        )


class SimulationDialog(QDialog):
    def __init__(self, vehicles, parent=None):
        super().__init__(parent)
        form, self.error, _buttons = _scaffold(
            self,
            "Lancer une perturbation",
            "Définissez une indisponibilité. La simulation signale les trajets "
            "impactés sans modifier les données historiques.",
            minimum_width=470,
        )
        self.vehicle = QComboBox()
        self.vehicle.addItem("Choisir un véhicule", None)
        for vehicle in vehicles:
            self.vehicle.addItem(f"{vehicle.registration} · {vehicle.kind}", vehicle.id)
        if len(self.vehicle) > 1:
            self.vehicle.setCurrentIndex(1)  # Premier véhicule présélectionné.
        self.start = _datetime_edit(
            QDateTime(2026, 11, 24, 7, 0)
        )
        self.end = _datetime_edit(QDateTime(2026, 11, 24, 10, 0))
        self.seed = QLineEdit("Perturbation personnalisée")
        self.seed.setPlaceholderText("Nom du scénario")
        form.addRow("Véhicule *", self.vehicle)
        form.addRow("Début *", self.start)
        form.addRow("Fin *", self.end)
        form.addRow("Libellé", self.seed)

    def _validate(self):
        if self.vehicle.currentData() is None:
            self.error.setText("Sélectionnez un véhicule.")
            return
        if self.end.dateTime() <= self.start.dateTime():
            self.error.setText("La fin doit être postérieure au début.")
            return
        self.accept()

    def values(self):
        label = self.seed.text().strip() or "Perturbation personnalisée"
        return (
            self.vehicle.currentData(),
            self.start.dateTime().toPyDateTime(),
            self.end.dateTime().toPyDateTime(),
            label,
        )


class StopFormDialog(QDialog):
    def __init__(self, lines, parent=None):
        super().__init__(parent)
        form, self.error, _buttons = _scaffold(
            self,
            "Ajouter un arrêt",
            "Créez un arrêt, éventuellement affecté à une ligne à une position donnée.",
        )
        self.name = QLineEdit()
        self.name.setPlaceholderText("Ex. Ankorondrano")
        self.line = QComboBox()
        self.line.addItem("Aucune ligne (arrêt libre)", None)
        for line in lines:
            self.line.addItem(f"{line.code} · {line.name}", line.id)
        self.position = QSpinBox()
        self.position.setRange(1, 99)
        self.position.setValue(1)
        form.addRow("Nom *", self.name)
        form.addRow("Ligne", self.line)
        form.addRow("Position (si ligne)", self.position)

    def _validate(self):
        if not self.name.text().strip():
            self.error.setText("Le nom de l'arrêt est requis.")
            return
        self.accept()

    def values(self):
        line_id = self.line.currentData()
        position = self.position.value() if line_id else None
        return self.name.text().strip(), line_id, position


class VehicleFormDialog(QDialog):
    STATUSES = VEHICLE_STATUSES

    def __init__(self, parent=None):
        super().__init__(parent)
        form, self.error, _buttons = _scaffold(
            self,
            "Ajouter un véhicule",
            "Créez un véhicule fictif. L'immatriculation doit être unique.",
            minimum_width=430,
        )
        self.registration = QLineEdit()
        self.registration.setPlaceholderText("Ex. VH-207")
        self.kind = QLineEdit()
        self.kind.setPlaceholderText("Ex. Bus standard")
        self.capacity = QSpinBox()
        self.capacity.setRange(1, 200)
        self.capacity.setValue(40)
        self.status = QComboBox()
        self.status.addItems(self.STATUSES)
        form.addRow("Immatriculation *", self.registration)
        form.addRow("Type *", self.kind)
        form.addRow("Capacité *", self.capacity)
        form.addRow("Statut", self.status)

    def _validate(self):
        if not self.registration.text().strip() or not self.kind.text().strip():
            self.error.setText("Immatriculation et type sont requis.")
            return
        self.accept()

    def values(self):
        return (
            self.registration.text().strip(), self.kind.text().strip(),
            self.capacity.value(), self.status.currentText(),
        )


class TripFormDialog(QDialog):
    def __init__(self, lines, vehicles, parent=None):
        super().__init__(parent)
        form, self.error, _buttons = _scaffold(
            self,
            "Planifier un trajet",
            "Planifiez un trajet : ligne active et véhicule disponible, "
            "sans chevauchement.",
            minimum_width=470,
        )
        self.line = QComboBox()
        for line in lines:
            if line.active:
                self.line.addItem(f"{line.code} · {line.name}", line.id)
        self.vehicle = QComboBox()
        self.vehicle.addItem("Choisir un véhicule", None)
        for vehicle in vehicles:
            self.vehicle.addItem(
                f"{vehicle.registration} · {vehicle.status}", vehicle.id
            )
        self.start = _datetime_edit(QDateTime(2026, 12, 1, 8, 0))
        self.end = _datetime_edit(QDateTime(2026, 12, 1, 8, 35))
        form.addRow("Ligne *", self.line)
        form.addRow("Véhicule *", self.vehicle)
        form.addRow("Départ prévu *", self.start)
        form.addRow("Arrivée prévue *", self.end)

    def _validate(self):
        if self.line.currentData() is None or self.vehicle.currentData() is None:
            self.error.setText("Choisissez une ligne et un véhicule.")
            return
        if self.end.dateTime() <= self.start.dateTime():
            self.error.setText("L'arrivée prévue doit suivre le départ prévu.")
            return
        self.accept()

    def values(self):
        return (
            self.line.currentData(), self.vehicle.currentData(),
            self.start.dateTime().toPyDateTime(),
            self.end.dateTime().toPyDateTime(),
        )


class IncidentFormDialog(QDialog):
    TYPES = INCIDENT_TYPES
    SEVERITIES = SEVERITIES

    def __init__(self, trips, parent=None):
        super().__init__(parent)
        form, self.error, _buttons = _scaffold(
            self,
            "Signaler un incident",
            "Associez un incident fictif à un trajet existant.",
            minimum_width=470,
        )
        self.trip = QComboBox()
        self.trip.addItem("Choisir un trajet", None)
        for trip in trips:
            self.trip.addItem(
                f"Trajet {trip.id} · L0{trip.line_id} · "
                f"{trip.planned_start:%d/%m %H:%M}",
                trip.id,
            )
        self.when = _datetime_edit(QDateTime(2026, 11, 24, 8, 0))
        self.type = QComboBox()
        self.type.addItems(self.TYPES)
        self.severity = QComboBox()
        self.severity.addItems(self.SEVERITIES)
        self.description = QLineEdit()
        self.description.setPlaceholderText("Description de la perturbation")
        self.duration = QSpinBox()
        self.duration.setRange(0, 600)
        self.duration.setValue(15)
        self.duration.setSuffix(" min")
        form.addRow("Trajet *", self.trip)
        form.addRow("Date/heure *", self.when)
        form.addRow("Type *", self.type)
        form.addRow("Gravité *", self.severity)
        form.addRow("Description *", self.description)
        form.addRow("Durée estimée", self.duration)

    def _validate(self):
        if self.trip.currentData() is None:
            self.error.setText("Choisissez un trajet.")
            return
        if not self.description.text().strip():
            self.error.setText("La description est requise.")
            return
        self.accept()

    def values(self):
        return (
            self.trip.currentData(),
            self.when.dateTime().toPyDateTime(),
            self.type.currentText(),
            self.description.text().strip(),
            self.severity.currentText(),
            self.duration.value(),
        )


class TripUpdateDialog(QDialog):
    """Enregistrer les heures réelles / changer le statut d'un trajet planifié."""

    def __init__(self, trip, parent=None):
        super().__init__(parent)
        form, self.error, _buttons = _scaffold(
            self,
            f"Mettre à jour le trajet {trip.id}",
            "Renseignez le déroulement réel. Un trajet réalisé exige "
            "les deux heures réelles.",
        )
        self.status = QComboBox()
        self.status.addItems(STATUSES)
        self.status.setCurrentText(trip.status)
        start = trip.actual_start or trip.planned_start
        end = trip.actual_end or trip.planned_end
        self.actual_start = _datetime_edit(QDateTime(start))
        self.actual_end = _datetime_edit(QDateTime(end))
        form.addRow("Statut *", self.status)
        form.addRow("Départ réel", self.actual_start)
        form.addRow("Arrivée réelle", self.actual_end)

    def _validate(self):
        if (
            self.status.currentText() == "realise"
            and self.actual_end.dateTime() <= self.actual_start.dateTime()
        ):
            self.error.setText(
                "Pour un trajet réalisé, l'arrivée réelle doit suivre "
                "le départ réel."
            )
            return
        self.accept()

    def values(self):
        return (
            self.actual_start.dateTime().toPyDateTime(),
            self.actual_end.dateTime().toPyDateTime(),
            self.status.currentText(),
        )
