"""Valeurs par défaut et validation des profils."""
DEFAULT = {"angle_min":0,"angle_max":180,"step_ms":80,"min_mm":20,"max_mm":4000,
           "angle_offset":0,"distance_offset_mm":0}

def validate(p):
    p = {**DEFAULT, **p}
    if not 0 <= p["angle_min"] < p["angle_max"] <= 180:
        raise ValueError("Plage angulaire invalide")
    if not 20 <= p["step_ms"] <= 1000 or not 20 <= p["min_mm"] < p["max_mm"] <= 4000:
        raise ValueError("Vitesse ou portée invalide")
    if abs(p["angle_offset"]) > 30 or abs(p["distance_offset_mm"]) > 500:
        raise ValueError("Correction hors limites")
    return p

def reference_correction(measured, reference):
    if measured <= 0 or reference <= 0:
        raise ValueError("Distances positives requises")
    return reference - measured
