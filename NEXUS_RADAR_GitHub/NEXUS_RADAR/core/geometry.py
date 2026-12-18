"""Géométrie plane en centimètres, origine au capteur, X droite et Y haut."""
import math

def polar_to_cartesian(angle, distance_mm):
    if not math.isfinite(angle) or not math.isfinite(distance_mm) or not 0 <= angle <= 180 or distance_mm < 0:
        raise ValueError("Mesure polaire invalide")
    a = math.radians(angle)
    return distance_mm / 10 * math.cos(a), distance_mm / 10 * math.sin(a)

def segment(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    return math.hypot(dx, dy), dx, dy, math.degrees(math.atan2(dy, dx))

def length(points, closed=False):
    p = list(points)
    if closed and len(p) > 1:
        p.append(p[0])
    return sum(segment(a, b)[0] for a, b in zip(p, p[1:]))

def polygon(points):
    p = list(points)
    if len(p) < 3 or len(set(p)) != len(p):
        raise ValueError("Au moins trois sommets distincts sont nécessaires")
    def cross(a, b, c):
        return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    def intersects(a,b,c,d):
        def on(a,b,c):
            return abs(cross(a,b,c)) < 1e-9 and min(a[0],b[0]) <= c[0] <= max(a[0],b[0]) and min(a[1],b[1]) <= c[1] <= max(a[1],b[1])
        return (cross(a,b,c)*cross(a,b,d)<0 and cross(c,d,a)*cross(c,d,b)<0) or on(a,b,c) or on(a,b,d) or on(c,d,a) or on(c,d,b)
    n = len(p)
    for i in range(n):
        for j in range(i+1, n):
            if j == i+1 or (i == 0 and j == n-1):
                continue
            if intersects(p[i], p[(i+1)%n], p[j], p[(j+1)%n]):
                raise ValueError("Le polygone se croise")
    area = abs(sum(p[i][0]*p[(i+1)%n][1]-p[(i+1)%n][0]*p[i][1] for i in range(n))) / 2
    if area < 1e-9:
        raise ValueError("Surface nulle")
    return area, length(p, True)

def units(cm):
    return cm * 10, cm, cm / 100
