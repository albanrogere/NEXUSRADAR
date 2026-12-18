"""Comparaison de points dans un repère explicitement partagé."""
import math

def compare(a, b, frame_a, frame_b, tolerance=5):
    if not frame_a or frame_a != frame_b:
        raise ValueError("Repères incompatibles")
    if tolerance <= 0:
        raise ValueError("Tolérance invalide")
    # Grille spatiale pour rechercher les voisins sans comparer toutes les paires.
    cells = {}
    for x,y in b:
        cells.setdefault((math.floor(x/tolerance),math.floor(y/tolerance)),[]).append((x,y))
    def near(x,y):
        i,j = math.floor(x/tolerance),math.floor(y/tolerance)
        return any(math.hypot(x-u,y-v) <= tolerance for di in (-1,0,1) for dj in (-1,0,1)
                   for u,v in cells.get((i+di,j+dj),[]))
    return [(x,y) for x,y in a if not near(x,y)]
