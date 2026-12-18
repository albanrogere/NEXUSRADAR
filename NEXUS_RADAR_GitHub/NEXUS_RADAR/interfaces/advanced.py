from PySide6.QtWidgets import (QLabel,QSpinBox,QDoubleSpinBox,QComboBox,QLineEdit,QPlainTextEdit,QFormLayout,
    QInputDialog,QFileDialog,QTableWidget,QTableWidgetItem)
from .base import Page,choices
from core.calibration import DEFAULT,validate,reference_correction
from core.simulation import DEFAULT_SCENE,Simulator
from core.comparison import compare
import json
import csv
from pathlib import Path

class Calibration(Page):
    def __init__(self,w):
        super().__init__(w)
        self.title("Calibration","Les corrections sont figées dans chaque nouvelle session.")
        self.fields={}
        form=QFormLayout()
        self.layout.addLayout(form)
        for k,label in [("angle_min","Angle minimal (°)"),("angle_max","Angle maximal (°)"),("step_ms","Stabilisation / pas (ms)"),
          ("min_mm","Distance minimale (mm)"),("max_mm","Distance maximale (mm)"),("angle_offset","Décalage angulaire (°)"),
          ("distance_offset_mm","Correction distance (mm)")]:
            v=QDoubleSpinBox()
            v.setRange(-500,4000)
            v.setDecimals(1)
            v.setValue(self.c.calibration[k])
            self.fields[k]=v
            form.addRow(label,v)
        r=self.row()
        self.button("Appliquer",self.apply,r)
        self.button("Enregistrer",self.save,r)
        self.profiles=QComboBox()
        r.addWidget(self.profiles)
        self.button("Ouvrir",self.load,r)
        self.fill()
        self.button("Assistant de référence",self.guide)
        self.layout.addStretch()
    def apply(self):
        if self.c.sid: raise ValueError("Arrêter la session avant de modifier la calibration")
        self.c.calibration=validate({k:v.value() for k,v in self.fields.items()})
        self.c.calibration["angle_min"]=int(self.c.calibration["angle_min"])
        self.c.calibration["angle_max"]=int(self.c.calibration["angle_max"])
        self.c.calibration["step_ms"]=int(self.c.calibration["step_ms"])
        self.c.notify("Calibration appliquée aux prochaines sessions")
    def save(self):
        self.apply()
        name,ok=QInputDialog.getText(self,"Calibration","Nom du profil")
        if ok and name:
            self.c.store.profile(name,self.c.calibration)
            self.fill()
    def fill(self):
        self.profiles.clear()
        self.profiles.addItems(list(self.c.store.profiles()))
    def load(self):
        p=self.c.store.profiles().get(self.profiles.currentText())
        if p:
            for k,v in self.fields.items(): v.setValue(p[k])
            self.apply()
    def guide(self):
        ref,ok=QInputDialog.getDouble(self,"Référence","Distance connue (mm)",100,20,4000,1)
        if not ok: return
        meas,ok=QInputDialog.getDouble(self,"Référence","Distance mesurée (mm)",100,20,4000,1)
        if ok:
            self.fields["distance_offset_mm"].setValue(reference_correction(meas,ref))
            self.info("Correction proposée. Vérifier les valeurs puis appliquer.")

class Data(Page):
    def __init__(self,w):
        super().__init__(w)
        self.title("Données","Analyse des mesures enregistrées pour la carte sélectionnée.")
        r=self.row()
        self.sessions=QComboBox()
        r.addWidget(self.sessions)
        self.source=QComboBox()
        choices(self.source,["Toutes","Arduino","Simulation"])
        r.addWidget(self.source)
        self.status=QComboBox()
        choices(self.status,["Tous","OK","NO_ECHO","RANGE"])
        r.addWidget(self.status)
        self.date=QLineEdit()
        self.date.setPlaceholderText("Date AAAA-MM-JJ")
        r.addWidget(self.date)
        self.button("Actualiser",self.fill,r)
        self.summary=QLabel()
        self.layout.addWidget(self.summary)
        import pyqtgraph as pg
        self.plot=pg.PlotWidget(background="#080B0A")
        self.plot.setLabel("left","Distance","mm")
        self.plot.setLabel("bottom","Index")
        self.layout.addWidget(self.plot,1)
        r=self.row()
        self.axis=QComboBox()
        choices(self.axis,["Temps relatif (s)","Angle (°)","Index","Répartition","Sessions"])
        r.addWidget(self.axis)
        self.button("Actualiser",self.render,r)
        self.button("CSV",lambda:self.export("csv"),r)
        self.button("JSON",lambda:self.export("json"),r)
        self.button("Comparer",self.compare,r)
        self.records=[]
        self.map_key=None
        self.fill()
    def fill(self):
        self.map_key=self.c.map_id
        self.sessions.clear()
        self.sessions.addItem("Toutes les sessions",None)
        for s in self.c.store.sessions(self.c.map_id):
            self.sessions.addItem(s["started"][:19]+" · "+s["source"],s["id"])
        self.render()
    def render(self):
        sid=self.sessions.currentData()
        sources={s["id"]:s for s in self.c.store.sessions(self.c.map_id)}
        rows=self.c.store.points(self.c.map_id,2147483647)
        self.records=[p for p in rows if (not sid or p["session_id"]==sid)
            and (self.source.currentData()=="Toutes" or sources[p["session_id"]]["source"]==self.source.currentData())
            and (self.status.currentData()=="Tous" or p["status"]==self.status.currentData())
            and self.date.text() in p["time"]]
        good=[p for p in self.records if p["x"] is not None]
        ds=[p["mm"] for p in good]
        self.summary.setText(f"{len(self.records)} mesures · {len(good)} exploitables · {len(self.records)-len(good)} invalides"
            + (f" · moyenne {sum(ds)/len(ds):.1f} mm · min/max {min(ds):g}/{max(ds):g} mm" if ds else ""))
        self.plot.clear()
        axis=self.axis.currentData()
        if axis=="Répartition":
            import numpy as np
            import pyqtgraph as pg
            if ds:
                counts,edges=np.histogram(ds,bins=20)
                self.plot.addItem(pg.BarGraphItem(x=(edges[:-1]+edges[1:])/2,height=counts,width=(edges[1]-edges[0])*.9,brush="#00B85C"))
        elif axis=="Sessions":
            import pyqtgraph as pg
            counts={}
            for p in good: counts[p["session_id"]]=counts.get(p["session_id"],0)+1
            if counts: self.plot.addItem(pg.BarGraphItem(x=list(range(len(counts))),height=list(counts.values()),width=.7,brush="#00B85C"))
        else:
            from datetime import datetime
            if axis=="Angle (°)": xs=[p["angle"] for p in good]
            elif axis=="Temps relatif (s)" and good:
                start=datetime.fromisoformat(good[0]["time"])
                xs=[(datetime.fromisoformat(p["time"])-start).total_seconds() for p in good]
            else: xs=list(range(len(good)))
            self.plot.plot(xs,ds,pen="#00B85C",symbol="o",symbolSize=3)
    def export(self,fmt):
        path,_=QFileDialog.getSaveFileName(self,"Exporter","analyse."+fmt,fmt.upper()+" (*."+fmt+")")
        if not path: return
        if fmt=="json": Path(path).write_text(json.dumps(self.records,ensure_ascii=False,indent=2),encoding="utf-8")
        else:
            with open(path,"w",newline="",encoding="utf-8-sig") as f:
                out=csv.DictWriter(f,fieldnames=["id","session_id","number","angle","mm","status","x","y","time"])
                out.writeheader()
                out.writerows(self.records)
    def compare(self):
        sessions=self.c.store.sessions(self.c.map_id)
        if len(sessions)<2: raise ValueError("Deux sessions dans le même repère sont nécessaires")
        labels=[s["started"]+" "+s["id"][:8] for s in sessions]
        a,ok=QInputDialog.getItem(self,"Comparer","Session A",labels,0,False)
        if not ok: return
        b,ok=QInputDialog.getItem(self,"Comparer","Session B",labels,1,False)
        if not ok: return
        frame=next(m["frame"] for m in self.c.store.maps() if m["id"]==self.c.map_id)
        rows=self.c.store.points(self.c.map_id,2147483647)
        def pts(i):
            return [(p["x"],p["y"]) for p in rows if p["session_id"]==sessions[labels.index(i)]["id"] and p["x"] is not None]
        delta=compare(pts(a),pts(b),frame,frame)
        self.info(f"{len(delta)} points de A sans voisin à 5 cm dans B. Vérifier que le capteur n’a pas bougé.")

class Simulation(Page):
    def __init__(self,w):
        super().__init__(w)
        self.title("Simulation","Environnement virtuel en cm. Les mesures sont marquées Simulation.")
        self.scene=QPlainTextEdit()
        self.scene.setPlainText(json.dumps(DEFAULT_SCENE,indent=2,ensure_ascii=False))
        self.layout.addWidget(self.scene,1)
        r=self.row()
        self.shape=QComboBox()
        choices(self.shape,["Mur","Rectangle","Cercle","Polygone","Pièce","Couloir"])
        r.addWidget(self.shape)
        self.button("Ajouter",self.add_shape,r)
        r=self.row()
        self.noise=QDoubleSpinBox()
        self.noise.setRange(0,20)
        self.noise.setValue(.15)
        self.noise.setPrefix("Bruit σ cm ")
        r.addWidget(self.noise)
        self.invalid=QDoubleSpinBox()
        self.invalid.setRange(0,1)
        self.invalid.setPrefix("Invalide ")
        r.addWidget(self.invalid)
        self.echo=QDoubleSpinBox()
        self.echo.setRange(0,1)
        self.echo.setPrefix("Faux écho ")
        r.addWidget(self.echo)
        r=self.row()
        self.button("Appliquer",self.apply,r)
        self.button("Démarrer",self.start,r)
        self.button("Arrêter",self.c.stop,r)
        self.button("Radar direct",lambda:w.go(1),r)
    def add_shape(self):
        kind=self.shape.currentData()
        examples={"Mur":"-100,150,200,5","Rectangle":"50,100,40,30","Cercle":"-50,120,20",
                  "Polygone":"[[-100,70],[-60,70],[-80,100]]","Pièce":"-200,0,400,300","Couloir":"100,300"}
        text,ok=QInputDialog.getText(self,"Forme","Coordonnées et dimensions en cm",text=examples[kind])
        if not ok: return
        scene=json.loads(self.scene.toPlainText())
        if kind=="Polygone":
            pts=json.loads(text)
            from core.geometry import polygon
            polygon(pts)
            scene.append({"type":"poly","points":pts})
        else:
            values=[float(v.strip()) for v in text.split(",")]
            if kind=="Cercle":
                x,y,r=values
                if r<=0: raise ValueError("Rayon positif requis")
                scene.append({"type":"circle","x":x,"y":y,"r":r})
            elif kind=="Couloir":
                width,depth=values
                if min(values)<=0: raise ValueError("Dimensions positives requises")
                scene.extend([{"type":"rect","x":-width/2-5,"y":0,"w":5,"h":depth},
                              {"type":"rect","x":width/2,"y":0,"w":5,"h":depth}])
            else:
                x,y,w,h=values
                if min(w,h)<=0: raise ValueError("Dimensions positives requises")
                scene.append({"type":"rect","x":x,"y":y,"w":w,"h":h})
        self.scene.setPlainText(json.dumps(scene,indent=2,ensure_ascii=False))
    def apply(self):
        if self.c.sid: raise ValueError("Arrêter la session avant de modifier la scène")
        scene=json.loads(self.scene.toPlainText())
        if not isinstance(scene,list): raise ValueError("Une liste de formes est attendue")
        from core.simulation import ray_distance
        for s in scene:
            if s.get("type") not in {"rect","circle","poly"}: raise ValueError("Forme inconnue")
        for a in range(0,181,5): ray_distance(a,scene)
        self.c.sim_scene=scene
        self.c.sim_options={"noise":self.noise.value(),"invalid":self.invalid.value(),"false_echo":self.echo.value()}
        self.c.notify("Scène de simulation appliquée")
    def start(self):
        self.apply()
        self.c.start("Simulation")
