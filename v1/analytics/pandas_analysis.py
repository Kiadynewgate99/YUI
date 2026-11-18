"""Analyse des lignes / véhicules avec pandas (module 6 du cahier des charges).

Le DataFrame est construit depuis les objets du repository (déjà filtrés par le
contrôleur) : une seule source de vérité, deux moteurs de calcul qui doivent
donner les mêmes résultats (vérifié par test). pandas sert aux groupby/agrégats,
le modèle (`service.py`) reste la référence des formules et des règles.
"""
import pandas as pd


def trips_dataframe(trips, lines, vehicles):
    """Construit le DataFrame des trajets avec retard et durée calculés."""
    line_code = {line.id: line.code for line in lines}
    vehicle_reg = {v.id: v.registration for v in vehicles}
    rows = []
    for t in trips:
        evaluated = t.status == "realise" and t.actual_start is not None and t.actual_end is not None
        rows.append({
            "trip_id": t.id,
            "line_id": t.line_id,
            "line_code": line_code.get(t.line_id, f"L{t.line_id}"),
            "vehicle_id": t.vehicle_id,
            "vehicle": vehicle_reg.get(t.vehicle_id, f"VH-{t.vehicle_id}"),
            "status": t.status,
            "planned_start": t.planned_start,
            "arrival_delay_min": (t.actual_end - t.planned_end).total_seconds() / 60 if evaluated else None,
            "duration_gap_min": (
                (t.actual_end - t.actual_start) - (t.planned_end - t.planned_start)
            ).total_seconds() / 60 if evaluated else None,
        })
    df = pd.DataFrame(rows, columns=[
        "trip_id", "line_id", "line_code", "vehicle_id", "vehicle",
        "status", "planned_start", "arrival_delay_min", "duration_gap_min",
    ])
    if len(df):
        df["planned_start"] = pd.to_datetime(df["planned_start"])
    return df


def delay_by_line(df):
    """Retard moyen à l'arrivée par ligne (même définition que le modèle)."""
    if df.empty or df["arrival_delay_min"].dropna().empty:
        return {}
    grouped = df.dropna(subset=["arrival_delay_min"]).groupby("line_code")["arrival_delay_min"].mean()
    return {code: round(float(value), 1) for code, value in grouped.items()}


def delay_by_vehicle(df):
    """Retard moyen à l'arrivée par véhicule."""
    if df.empty or df["arrival_delay_min"].dropna().empty:
        return {}
    grouped = df.dropna(subset=["arrival_delay_min"]).groupby("vehicle")["arrival_delay_min"].mean()
    return {reg: round(float(value), 1) for reg, value in grouped.items()}


def incidents_by_line(df, incidents):
    """Nombre d'incidents par ligne du trajet concerné."""
    trip_line = dict(zip(df["trip_id"], df["line_code"])) if not df.empty else {}
    counts = {code: 0 for code in sorted(set(df["line_code"]))} if not df.empty else {}
    for inc in incidents:
        code = trip_line.get(inc.trip_id)
        if code in counts:
            counts[code] += 1
    return counts


def line_ranking(df):
    """Classement des lignes par retard moyen croissant (meilleure d'abord)."""
    by_line = delay_by_line(df)
    return sorted(
        ({"code": code, "mean_delay": value} for code, value in by_line.items()),
        key=lambda r: r["mean_delay"],
    )


def heatmap_data(df):
    """Retard moyen par ligne x tranche horaire de départ (pivot_table pandas).

    Retourne {"index": [L01..], "columns": [06-07h, 07-08h, 08-09h, 09h+],
    "values": [[...]]} avec None pour les cellules sans trajet évaluable.
    """
    buckets = ["06-07h", "07-08h", "08-09h", "09h+"]
    if df.empty:
        return {"index": [], "columns": buckets, "values": []}
    work = df.dropna(subset=["arrival_delay_min"]).copy()
    if work.empty:
        return {"index": sorted(df["line_code"].unique()), "columns": buckets,
                "values": [[None] * 4 for _ in sorted(df["line_code"].unique())]}
    hours = pd.to_datetime(work["planned_start"]).dt.hour
    work["bucket"] = pd.cut(
        hours, bins=[-1, 6, 7, 8, 23], labels=buckets
    )
    pivot = work.pivot_table(index="line_code", columns="bucket",
                              values="arrival_delay_min", aggfunc="mean", observed=False)
    pivot = pivot.reindex(columns=buckets)
    values = [[None if pd.isna(v) else round(float(v), 1) for v in row] for row in pivot.to_numpy()]
    return {"index": list(pivot.index.astype(str)), "columns": buckets, "values": values}


def analyse_lignes(trips, incidents, lines, vehicles):
    """Point d'entrée pandas : DataFrame + les 4 agrégats de la page Analyse."""
    df = trips_dataframe(trips, lines, vehicles)
    return {
        "dataframe": df,
        "delay_by_line": delay_by_line(df),
        "delay_by_vehicle": delay_by_vehicle(df),
        "incidents_by_line": incidents_by_line(df, incidents),
        "ranking": line_ranking(df),
        "heatmap": heatmap_data(df),
    }
