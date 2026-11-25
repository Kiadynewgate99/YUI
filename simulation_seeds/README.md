# Seeds de simulation Yui

Chaque fichier JSON décrit un scénario de perturbation reproductible. Les seeds ne modifient jamais l’historique SQLite : ils fournissent uniquement des paramètres à injecter dans `AppController.simulate_custom()`.

## Format

```json
{
  "id": "vehicle_unavailable_peak",
  "label": "Indisponibilité en heure de pointe",
  "description": "Un véhicule est indisponible pendant la pointe du matin.",
  "vehicle_id": 2,
  "start": "2026-11-24T07:00:00",
  "end": "2026-11-24T10:00:00",
  "expected_effect": "Signaler les trajets planifiés du véhicule 2 qui chevauchent la période."
}
```

## Utilisation Python

```python
import json
from datetime import datetime
from v1.controllers.app_controller import AppController

with open('simulation_seeds/vehicle_unavailable_peak.json', encoding='utf-8') as stream:
    seed = json.load(stream)

controller = AppController()
result = controller.simulate_custom(
    seed['vehicle_id'],
    datetime.fromisoformat(seed['start']),
    datetime.fromisoformat(seed['end']),
    seed['label'],
)
print(result['impacted_trip_ids'])
```

## Scénarios fournis

- `vehicle_unavailable_peak.json` : indisponibilité en pointe du matin ;
- `vehicle_unavailable_evening.json` : indisponibilité en pointe du soir ;
- `vehicle_unavailable_maintenance.json` : fenêtre longue de maintenance planifiée.
