"""Stockage transactionnel des cartes et sessions."""
import json
import sqlite3
import uuid
import zipfile
import math
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from .geometry import polar_to_cartesian

VERSION = 1

def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")

def uid():
    return str(uuid.uuid4())

def dumps(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False)

def backup_file(source, destination):
    dest=Path(destination)
    if dest.resolve()==Path(source).resolve():
        raise FileExistsError("La sauvegarde cible est la base active")
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open("xb"):
        pass
    try:
        with closing(sqlite3.connect(source)) as src, closing(sqlite3.connect(dest)) as target:
            src.backup(target)
    except Exception:
        dest.unlink(missing_ok=True)
        raise

class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA journal_mode=WAL")
        version = self.db.execute("PRAGMA user_version").fetchone()[0]
        if version > VERSION:
            self.db.close()
            raise ValueError("Format de base plus récent que ce logiciel")
        if version == 0:
            with self.db:
                self.db.executescript("""
                CREATE TABLE maps(id TEXT PRIMARY KEY, name TEXT NOT NULL, description TEXT NOT NULL,
                  created TEXT NOT NULL, modified TEXT NOT NULL, frame TEXT NOT NULL, meta TEXT NOT NULL);
                CREATE TABLE sessions(id TEXT PRIMARY KEY, map_id TEXT NOT NULL REFERENCES maps(id) ON DELETE CASCADE,
                  started TEXT NOT NULL, ended TEXT, source TEXT NOT NULL, calibration TEXT NOT NULL);
                CREATE TABLE measurements(id INTEGER PRIMARY KEY, session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
                  number INTEGER NOT NULL, angle REAL NOT NULL, mm REAL NOT NULL, status TEXT NOT NULL,
                  x REAL, y REAL, time TEXT NOT NULL, UNIQUE(session_id,number));
                CREATE INDEX meas_session ON measurements(session_id);
                CREATE TABLE annotations(id TEXT PRIMARY KEY, map_id TEXT NOT NULL REFERENCES maps(id) ON DELETE CASCADE,
                  data TEXT NOT NULL);
                CREATE TABLE profiles(id TEXT PRIMARY KEY, data TEXT NOT NULL);
                CREATE TABLE settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
                PRAGMA user_version=1;
                """)
        if self.db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise ValueError("Base endommagée. Conserver le fichier et restaurer une sauvegarde.")
    def close(self):
        self.db.close()
    def rows(self, sql, args=()):
        return [dict(r) for r in self.db.execute(sql, args)]
    def create_map(self, name, description="", frame=None):
        if not name.strip():
            raise ValueError("Nom vide")
        key, t = uid(), now()
        with self.db:
            self.db.execute("INSERT INTO maps VALUES(?,?,?,?,?,?,?)",
                (key,name.strip(),description,t,t,frame or uid(),dumps({"unit":"cm","layers":{}})))
        return key
    def maps(self):
        return self.rows("""SELECT m.*, (SELECT count(*) FROM sessions s WHERE s.map_id=m.id) sessions,
          (SELECT count(*) FROM measurements p JOIN sessions s ON p.session_id=s.id WHERE s.map_id=m.id) measurements
          FROM maps m ORDER BY modified DESC""")
    def touch(self, key):
        self.db.execute("UPDATE maps SET modified=? WHERE id=?", (now(),key))
    def rename(self, key, name):
        if not name.strip(): raise ValueError("Nom vide")
        with self.db:
            self.db.execute("UPDATE maps SET name=? WHERE id=?", (name.strip(),key))
            self.touch(key)
    def delete(self, key):
        with self.db:
            self.db.execute("DELETE FROM maps WHERE id=?", (key,))
    def start_session(self, key, source, calibration):
        sid = uid()
        with self.db:
            self.db.execute("INSERT INTO sessions VALUES(?,?,?,?,?,?)",
                (sid,key,now(),None,source,dumps(calibration)))
            self.touch(key)
        return sid
    def end_session(self, sid):
        with self.db:
            self.db.execute("UPDATE sessions SET ended=? WHERE id=?", (now(),sid))
    def add_measurement(self, sid, m, calibration):
        angle = m.angle + float(calibration.get("angle_offset",0))
        mm = m.distance_mm + float(calibration.get("distance_offset_mm",0))
        valid = m.status == "OK" and 0 <= angle <= 180 and float(calibration.get("min_mm",20)) <= mm <= float(calibration.get("max_mm",4000))
        x,y = polar_to_cartesian(angle,mm) if valid else (None,None)
        with self.db:
            cur = self.db.execute("""INSERT OR IGNORE INTO measurements(session_id,number,angle,mm,status,x,y,time)
              VALUES(?,?,?,?,?,?,?,?)""", (sid,m.number,m.angle,m.distance_mm,m.status,x,y,now()))
            return cur.rowcount > 0
    def points(self, key, limit=20000):
        return self.rows("""SELECT p.* FROM measurements p JOIN sessions s ON p.session_id=s.id
          WHERE s.map_id=? ORDER BY p.id DESC LIMIT ?""",(key,limit))[::-1]
    def sessions(self, key):
        return self.rows("SELECT * FROM sessions WHERE map_id=? ORDER BY started DESC",(key,))
    def annotate(self, key, data, aid=None):
        aid = aid or uid()
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO annotations VALUES(?,?,?)",(aid,key,dumps(data))
            )
            self.touch(key)
        return aid
    def annotations(self,key):
        return [(r["id"],json.loads(r["data"])) for r in self.rows("SELECT * FROM annotations WHERE map_id=?",(key,))]
    def remove_annotation(self, aid):
        with self.db:
            self.db.execute("DELETE FROM annotations WHERE id=?",(aid,))
    def setting(self, key, default=None):
        r = self.db.execute("SELECT value FROM settings WHERE key=?",(key,)).fetchone()
        return json.loads(r[0]) if r else default
    def set_setting(self,key,value):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO settings VALUES(?,?)",(key,dumps(value)))
    def profile(self, name, data):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO profiles VALUES(?,?)",(name,dumps(data)))
    def profiles(self):
        return {r["id"]:json.loads(r["data"]) for r in self.rows("SELECT * FROM profiles")}
    def backup(self, destination):
        backup_file(self.path,destination)
    def export_map(self, key, path):
        maps = self.rows("SELECT * FROM maps WHERE id=?",(key,))
        if not maps: raise ValueError("Carte inconnue")
        data = {"version":VERSION,"map":maps[0],"sessions":self.sessions(key),
          "measurements":self.points(key, 2147483647),"annotations":self.rows("SELECT * FROM annotations WHERE map_id=?",(key,))}
        with zipfile.ZipFile(path,"x",compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr("map.json",dumps(data))
    def import_map(self, path):
        with zipfile.ZipFile(path) as z:
            if z.namelist() != ["map.json"] or z.getinfo("map.json").file_size > 100_000_000:
                raise ValueError("Archive non reconnue ou trop volumineuse")
            data = json.loads(z.read("map.json"))
        if data.get("version") != VERSION:
            raise ValueError("Version de carte non prise en charge")
        m = data["map"]
        if not isinstance(m.get("name"),str) or not m["name"].strip() or not m.get("frame"):
            raise ValueError("Métadonnées de carte invalides")
        json.loads(m["meta"])
        for session in data["sessions"]:
            json.loads(session["calibration"])
            if session["source"] not in {"Arduino","Simulation"}:
                raise ValueError("Source de session inconnue")
        for p in data["measurements"]:
            if not isinstance(p["angle"],(int,float)) or not 0 <= p["angle"] <= 180:
                raise ValueError("Angle de mesure invalide")
            if p["status"] not in {"OK","NO_ECHO","RANGE"}:
                raise ValueError("Statut de mesure invalide")
            if p["status"]=="OK" and not 20 <= p["mm"] <= 4000:
                raise ValueError("Distance de mesure invalide")
            if p["status"]!="OK" and p["mm"]!=-1:
                raise ValueError("Distance absente incohérente")
            if (p["x"] is None)!=(p["y"] is None):
                raise ValueError("Coordonnées incomplètes")
            if p["x"] is not None and not all(math.isfinite(v) for v in (p["x"],p["y"])):
                raise ValueError("Coordonnées invalides")
        for a in data["annotations"]:
            json.loads(a["data"])
        key = uid()
        ids = {}
        with self.db:
            self.db.execute("INSERT INTO maps VALUES(?,?,?,?,?,?,?)",
              (key,m["name"]+" (import)",m["description"],now(),now(),m["frame"],m["meta"]))
            for s in data["sessions"]:
                sid = uid()
                ids[s["id"]] = sid
                self.db.execute("INSERT INTO sessions VALUES(?,?,?,?,?,?)",
                  (sid,key,s["started"],s["ended"],s["source"],s["calibration"]))
            for p in data["measurements"]:
                self.db.execute("""INSERT INTO measurements(session_id,number,angle,mm,status,x,y,time)
                  VALUES(?,?,?,?,?,?,?,?)""",(ids[p["session_id"]],p["number"],p["angle"],p["mm"],p["status"],p["x"],p["y"],p["time"]))
            for a in data["annotations"]:
                self.db.execute("INSERT INTO annotations VALUES(?,?,?)",(uid(),key,a["data"]))
        return key
