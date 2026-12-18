"""Simulation géométrique approximative, sans prétention de reproduire les échos réels."""
import math
import random

DEFAULT_SCENE = [
    {"type":"rect","x":-220,"y":0,"w":440,"h":300},
    {"type":"rect","x":65,"y":110,"w":45,"h":35,"solid":True},
    {"type":"circle","x":-65,"y":155,"r":25},
]

def ray_distance(angle, shapes):
    dx, dy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    hits = []
    for shape in shapes:
        typ = shape["type"]
        if typ == "circle":
            x,y,r = shape["x"],shape["y"],shape["r"]
            b = x*dx+y*dy
            disc = b*b-(x*x+y*y-r*r)
            if disc >= 0:
                hits.extend(t for t in (b-math.sqrt(disc), b+math.sqrt(disc)) if t > 0)
            continue
        if typ == "rect":
            x,y,w,h = (shape[k] for k in ("x","y","w","h"))
            p = [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]
        elif typ == "poly":
            p = shape["points"]
        else:
            continue
        for a,b in zip(p, p[1:]+p[:1]):
            sx,sy = b[0]-a[0],b[1]-a[1]
            det = dx*sy-dy*sx
            if abs(det) < 1e-9:
                continue
            t = (a[0]*sy-a[1]*sx)/det
            u = (a[0]*dy-a[1]*dx)/det
            if t > 0 and 0 <= u <= 1:
                hits.append(t)
    return min(hits) if hits else None

class Simulator:
    def __init__(self, scene=None, noise=0, false_echo=0, invalid=0, beam=8, seed=None):
        self.scene = scene if scene is not None else DEFAULT_SCENE
        self.noise, self.false_echo, self.invalid, self.beam = noise, false_echo, invalid, beam
        self.rng = random.Random(seed)
        self.angle, self.direction, self.number = 0, 1, 0
    def step(self, low=0, high=180):
        from .protocol import Measurement
        self.angle = max(low, min(high, self.angle))
        a = self.angle
        values = [ray_distance(max(0,min(180,a+offset)), self.scene) for offset in (-self.beam/2,0,self.beam/2)]
        values = [v for v in values if v is not None]
        d = min(values) if values else None
        if self.rng.random() < self.false_echo:
            d = self.rng.uniform(5, 80)
        if d is not None:
            d += self.rng.gauss(0, self.noise)
        mm = round(d*10) if d is not None else -1
        status = "OK" if 20 <= mm <= 4000 else "NO_ECHO"
        if self.rng.random() < self.invalid:
            status = "NO_ECHO"
        m = Measurement(self.number, a, mm if status == "OK" else -1, status)
        self.number += 1
        if a >= high: self.direction = -1
        if a <= low: self.direction = 1
        self.angle += self.direction
        return m
