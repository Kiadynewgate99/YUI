"""Dataset de référence V2 : arrêts réels d'Antananarivo, distances et qualité de route.

Sources des noms : lignes de taxi-be réelles (Wikipédia, « Liste des lignes de transport
en commun d'Antananarivo ») et arrêts documentés (Moovit, guides taxi-be 2026) :
Analakely, Soarano, Ambohijatovo, Behoririka, Tsaralalana, Ampefiloha, Mahamasina,
Anosibe, Anosy, Ambanidia, Ankatso, Ambolokandrina, Mandroseza, Mahazoarivo, Ambohipo,
67 Ha, Itaosy, Anosizato, Ampitatafika, Androhibe, Manjakaray, Ankadifotsy, Ambatomainty,
Ambohitrarahaba, Ivandry, Ankorondrano, Antanimena, Ambohimanarina.

Les coordonnées sont les centroïdes approximatifs des quartiers (dessin du graphe
en plan, pas de géolocalisation précise). Les distances par tronçon sont des
estimations de distance routière entre arrêts consécutifs, la qualité de route
(bonne/moyenne/mauvaise) reflète l'état habituel de l'axe (grands boulevards
goudronnés vs voies dégradées de périphérie).

Poids d'un tronçon (temps de parcours estimé, minutes) :
    poids = distance_km / vitesse(qualité) * 60
    vitesse : bonne 28 km/h, moyenne 18 km/h, mauvaise 10 km/h (trafic tananarivien)
"""

# nom -> (latitude, longitude, zone)
STOPS = {
    "Analakely": (-18.910, 47.528, "Centre"),
    "Soarano": (-18.913, 47.518, "Centre-ouest"),
    "Behoririka": (-18.908, 47.524, "Centre"),
    "Tsaralalana": (-18.912, 47.520, "Centre-ouest"),
    "Ampefiloha": (-18.918, 47.508, "Ouest"),
    "Ambohijatovo": (-18.920, 47.522, "Sud-ouest centre"),
    "Anosy": (-18.925, 47.531, "Sud centre"),
    "Mahamasina": (-18.926, 47.517, "Sud-ouest"),
    "Isotry": (-18.918, 47.514, "Ouest"),
    "Anosibe": (-18.932, 47.532, "Sud"),
    "Ambanidia": (-18.922, 47.545, "Est"),
    "Ankatso": (-18.915, 47.555, "Est"),
    "Ambolokandrina": (-18.935, 47.565, "Est"),
    "Androhibe": (-18.915, 47.578, "Est"),
    "Mandroseza": (-18.938, 47.545, "Sud-est"),
    "Mahazoarivo": (-18.935, 47.552, "Sud-est"),
    "Ambohipo": (-18.945, 47.535, "Sud-est"),
    "Antanimena": (-18.902, 47.533, "Nord centre"),
    "Ankorondrano": (-18.900, 47.532, "Nord-est"),
    "Ivandry": (-18.883, 47.535, "Nord"),
    "Ambodivona": (-18.895, 47.537, "Nord-est"),
    "Manjakaray": (-18.886, 47.548, "Nord-est"),
    "Ankadifotsy": (-18.898, 47.550, "Est-nord"),
    "Ambatomainty": (-18.897, 47.560, "Est-nord"),
    "Ambohitrarahaba": (-18.880, 47.565, "Nord-est"),
    "67 Ha": (-18.888, 47.508, "Nord-ouest"),
    "Itaosy": (-18.920, 47.468, "Ouest"),
    "Ampitatafika": (-18.935, 47.500, "Sud-ouest"),
    "Anosizato": (-18.945, 47.490, "Sud-ouest"),
    "Ambohimanarina": (-18.905, 47.492, "Nord-ouest"),
    "Sabotsy Namehana": (-18.855, 47.560, "Nord-est lointain"),
}

SPEED_KMH = {"bonne": 28.0, "moyenne": 18.0, "mauvaise": 10.0}

# Lignes de référence : sequence d'arrets + (distance_km, qualite) par troncon.
# Les codes reprennent les numeros taxi-be reels quand ils existent.
LINES = [
    {"code": "105", "name": "Analakely - Ambohimanarina",
     "stops": ["Analakely", "Behoririka", "Tsaralalana", "Ampefiloha", "Mahamasina", "Ambohimanarina"],
     "segments": [(1.2, "bonne"), (0.8, "moyenne"), (1.5, "bonne"), (1.8, "moyenne"), (2.6, "mauvaise")]},
    {"code": "017", "name": "Ambohipo - Mahamasina",
     "stops": ["Ambohipo", "Mandroseza", "Mahazoarivo", "Anosibe", "Ambanidia", "Mahamasina"],
     "segments": [(1.4, "bonne"), (1.6, "bonne"), (2.0, "moyenne"), (1.7, "moyenne"), (2.2, "bonne")]},
    {"code": "182", "name": "Ambohijatovo - Ambolokandrina",
     "stops": ["Ambohijatovo", "Anosy", "Anosibe", "Ambanidia", "Ankatso", "Ambolokandrina"],
     "segments": [(1.0, "bonne"), (1.2, "moyenne"), (1.5, "moyenne"), (1.8, "bonne"), (1.6, "moyenne")]},
    {"code": "009", "name": "Anosizato - Analakely",
     "stops": ["Anosizato", "Ampitatafika", "Itaosy", "Mahamasina", "Ambohijatovo", "Analakely"],
     "segments": [(1.6, "mauvaise"), (2.4, "mauvaise"), (3.4, "bonne"), (1.6, "bonne"), (1.4, "moyenne")]},
    {"code": "165", "name": "Anosibe - Androhibe",
     "stops": ["Anosibe", "Ankatso", "Ambolokandrina", "Androhibe"],
     "segments": [(1.4, "bonne"), (1.2, "bonne"), (1.8, "moyenne")]},
    {"code": "109", "name": "67 Ha - Ambohitrarahaba",
     "stops": ["67 Ha", "Ambatomainty", "Manjakaray", "Ankadifotsy", "Ambohitrarahaba"],
     "segments": [(3.0, "mauvaise"), (2.2, "moyenne"), (1.6, "bonne"), (2.4, "moyenne")]},
    {"code": "129", "name": "Analakely - Ambohipo",
     "stops": ["Analakely", "Ambohijatovo", "Anosy", "Anosibe", "Mandroseza", "Ambohipo"],
     "segments": [(1.3, "bonne"), (1.1, "bonne"), (1.0, "moyenne"), (2.6, "bonne"), (1.4, "bonne")]},
    {"code": "ANA-IVY", "name": "Analakely - Ivandry (via Antanimena)",
     "stops": ["Analakely", "Antanimena", "Ankorondrano", "Ivandry"],
     "segments": [(1.8, "bonne"), (1.2, "bonne"), (2.8, "moyenne")]},
    {"code": "196", "name": "Analakely - Sabotsy Namehana",
     "stops": ["Analakely", "Ambodivona", "Manjakaray", "Ambohitrarahaba", "Sabotsy Namehana"],
     "segments": [(2.0, "moyenne"), (1.8, "bonne"), (2.6, "mauvaise"), (4.2, "mauvaise")]},
]


def segment_weight(distance_km, quality):
    """Poids (minutes) d'un tronçon selon distance et qualité de route."""
    if quality not in SPEED_KMH:
        raise ValueError(f"Qualité inconnue : {quality!r} (attendu {sorted(SPEED_KMH)})")
    if distance_km <= 0:
        raise ValueError("La distance d'un tronçon doit être positive.")
    return max(1, round(distance_km / SPEED_KMH[quality] * 60))


def all_segments():
    """Liste plate des tronçons : {line, from, to, distance_km, quality, weight}."""
    rows = []
    for line in LINES:
        stops = line["stops"]
        for (a, b), (dist, quality) in zip(zip(stops, stops[1:]), line["segments"]):
            rows.append({
                "line": line["code"], "from": a, "to": b,
                "distance_km": dist, "quality": quality,
                "weight": segment_weight(dist, quality),
            })
    return rows


def segment_map():
    """{(depuis, vers): tronçon} pour retrouver distance/qualité par arête du graphe."""
    return {(s["from"], s["to"]): s for s in all_segments()}


def stop_names():
    return list(STOPS.keys())


def stop_coordinates():
    return {name: (lat, lon) for name, (lat, lon, _zone) in STOPS.items()}
