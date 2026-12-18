from PySide6.QtCore import QTimer
from core.protocol import Measurement
from core.serial_link import SerialLink
from core.simulation import Simulator
from core.calibration import DEFAULT
from core.store import now
from collections import deque
import queue
import time
import threading

class Controller:
    """État partagé, modifié uniquement depuis le thread graphique."""
    def __init__(self, store):
        self.store = store
        self.settings = store.setting("preferences",{"language":"Français","unit":"cm","theme":"Sombre","port":"","baud":115200,"refresh":100,"backup_dir":str(store.path.parent/"backups"),"autosave":True,"grid":True})
        self.calibration = dict(DEFAULT)
        self.link = SerialLink()
        self.connected = ""
        self.verified = False
        self.handshake_started = self.last_ping = 0
        self.sensor_status = None
        self.mode = "Arrêté"
        self.sid = None
        self.map_id = None
        self.angle = 90
        self.history = deque(maxlen=800)
        self.log = deque(maxlen=500)
        self.count = 0
        self.sweeps = 0
        self.last_direction = 0
        self.minimum = self.maximum = self.distance = None
        self.started = None
        self.last = None
        self.times = deque(maxlen=100)
        self.sim = Simulator()
        self.sim_scene = None
        self.sim_options = {}
        self.paused_source = None
        self.timer = QTimer()
        self.timer.timeout.connect(self.tick)
        self.timer.start(20)
        self.next_sim = 0
        self.next_backup = time.monotonic()+300
        self.backup_events=queue.Queue()
        self.backup_thread=None
        self.cache = []
        self.raw_cache = []
        maps = store.maps()
        self.open_map(maps[0]["id"] if maps else store.create_map("Carte de travail"))
    def notify(self,msg):
        self.log.append(f"{now()[11:19]}  {msg}")
    def format_distance(self,cm):
        if cm is None: return "—"
        unit=self.settings.get("unit","cm")
        value=cm*10 if unit=="mm" else cm/100 if unit=="m" else cm
        return f"{value:.2f} {unit}"
    def open_map(self,key):
        if self.sid: self.stop()
        self.map_id = key
        rows=self.store.points(key)
        self.cache = [(p["x"],p["y"]) for p in rows if p["x"] is not None]
        from .geometry import polar_to_cartesian
        self.raw_cache = [polar_to_cartesian(p["angle"],p["mm"]) for p in rows if p["status"]=="OK"]
        self.notify("Carte ouverte")
    def start(self,source):
        if self.paused_source == source and self.sid:
            self.mode = source
            self.paused_source = None
            if source == "Arduino": self.link.send("START")
            self.next_sim = 0
            self.notify("Session reprise")
            return
        if self.sid: self.stop()
        if source == "Arduino" and not self.verified:
            raise ValueError("Connecter un port et attendre la réponse PONG")
        self.sid = self.store.start_session(self.map_id,source,self.calibration)
        self.mode = source
        self.count = 0
        self.sweeps = 0
        self.last_direction = 0
        self.minimum = self.maximum = self.distance = None
        self.history.clear()
        self.times.clear()
        self.started = time.monotonic()
        if source == "Arduino":
            self.link.send("SET_ANGLE_RANGE",self.calibration["angle_min"],self.calibration["angle_max"])
            self.link.send("SET_SPEED",self.calibration["step_ms"])
            self.link.send("START")
        else:
            self.sim = Simulator(scene=self.sim_scene,seed=42,**self.sim_options)
            self.next_sim = 0
        self.notify("Session démarrée · "+source)
    def stop(self):
        if (self.mode == "Arduino" or self.paused_source == "Arduino") and self.connected:
            self.link.send("STOP")
        if self.sid:
            self.store.end_session(self.sid)
            self.sid = None
        self.mode = "Arrêté"
        self.paused_source = None
        self.notify("Session arrêtée")
    def pause(self):
        if self.mode not in {"Arduino","Simulation"}: return
        self.paused_source = self.mode
        if self.mode == "Arduino": self.link.send("STOP")
        self.mode = "Pause"
        self.notify("Session en pause")
    def accept(self,m):
        if not self.sid: return
        if not self.store.add_measurement(self.sid,m,self.calibration): return
        direction=(m.angle>self.angle)-(m.angle<self.angle)
        if direction and self.last_direction and direction!=self.last_direction:
            self.sweeps+=1
        if direction: self.last_direction=direction
        self.angle = m.angle
        self.sensor_status = m.status
        self.count += 1
        self.last = now()
        self.times.append(time.monotonic())
        if m.status == "OK":
            from .geometry import polar_to_cartesian
            self.raw_cache.append(polar_to_cartesian(m.angle,m.distance_mm))
            if len(self.raw_cache)>20000: self.raw_cache=self.raw_cache[-20000:]
            self.distance = m.distance_mm/10
            self.minimum = self.distance if self.minimum is None else min(self.minimum,self.distance)
            self.maximum = self.distance if self.maximum is None else max(self.maximum,self.distance)
            self.history.append((m.angle,self.distance))
            from core.geometry import polar_to_cartesian
            a = m.angle+self.calibration["angle_offset"]
            d = m.distance_mm+self.calibration["distance_offset_mm"]
            if 0 <= a <= 180 and self.calibration["min_mm"] <= d <= self.calibration["max_mm"]:
                self.cache.append(polar_to_cartesian(a,d))
                if len(self.cache)>20000: self.cache = self.cache[-20000:]
        else:
            self.distance = None
    def tick(self):
        while True:
            try: self.notify(self.backup_events.get_nowait())
            except queue.Empty: break
        while True:
            try: kind,value = self.link.events.get_nowait()
            except queue.Empty: break
            if kind == "connected":
                self.connected = value
                self.verified = False
                self.handshake_started = self.last_ping = time.monotonic()
                self.notify("Connexion réussie · "+value)
                self.link.send("PING")
            elif kind == "disconnected":
                self.connected = ""
                self.verified = False
                if self.mode == "Arduino" or self.paused_source == "Arduino": self.stop()
                self.notify("Connexion série fermée")
            elif kind == "message" and isinstance(value,Measurement):
                if self.mode == "Arduino": self.accept(value)
            elif kind == "message" and isinstance(value,tuple) and value[0]=="PONG":
                self.verified=True
                self.notify("Protocole NXR1 confirmé")
            elif kind == "line": self.notify(value)
            elif kind == "error": self.notify("Erreur série · "+value)
        t = time.monotonic()
        if self.connected and not self.verified:
            if t-self.handshake_started > 7:
                self.notify("Délai dépassé · aucune réponse NXR1")
                self.link.disconnect()
                self.connected=""
            elif t-self.last_ping > 1:
                self.link.send("PING")
                self.last_ping=t
        if self.mode == "Simulation" and t >= self.next_sim:
            self.accept(self.sim.step(self.calibration["angle_min"],self.calibration["angle_max"]))
            self.next_sim = t+self.calibration["step_ms"]/1000
        if self.settings.get("autosave",True) and t >= self.next_backup:
            self.next_backup = t+300
            self.backup_async()
    def backup_async(self):
        if not self.settings.get("autosave",True): return
        if self.backup_thread and self.backup_thread.is_alive(): return
        from pathlib import Path
        from core.store import backup_file
        import uuid
        path=Path(self.settings["backup_dir"])/("nexus-"+uuid.uuid4().hex+".sqlite")
        source=self.store.path
        def copy():
            try:
                backup_file(source,path)
                self.backup_events.put("Sauvegarde automatique réussie")
            except Exception as exc:
                self.backup_events.put("Échec de sauvegarde · "+str(exc))
        self.backup_thread=threading.Thread(target=copy,daemon=True)
        self.backup_thread.start()
    def save_settings(self):
        self.store.set_setting("preferences",self.settings)
    def shutdown(self):
        self.stop()
        self.link.disconnect()
        self.timer.stop()
        if self.backup_thread: self.backup_thread.join(timeout=5)
