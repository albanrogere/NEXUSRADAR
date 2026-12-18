from PySide6.QtWidgets import (QLabel,QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox,QCheckBox,QListWidget,
    QInputDialog,QFileDialog,QTableWidget,QTableWidgetItem,QAbstractItemView,QSlider)
from .base import Page,choices
from widgets.canvas import MapCanvas
from core.geometry import segment,length,polygon,units
import csv
import json
import tempfile
from pathlib import Path
from PySide6.QtCore import Qt

class Builder(Page):
    def __init__(self,w):
        super().__init__(w)
        self.title("Éditeur de carte","Origine au capteur · X vers la droite · Y vers le haut · coordonnées en cm")
        self.canvas = MapCanvas()
        self.canvas.snap = True
        self.map_key = None
        self.layout.addWidget(self.canvas,1)
        self.canvas.selected.connect(self.pick)
        self.coords = QLabel("—")
        self.layout.addWidget(self.coords)
        r = self.row()
        self.button("Zoom +",lambda:self.zoom(1.2),r)
        self.button("Zoom −",lambda:self.zoom(1/1.2),r)
        self.button("Centrer",self.canvas.reset_view,r)
        for layer in ("Mesures","Brutes","Annotations","Repères","Trajets"):
            box = QCheckBox(self.t(layer))
            box.setChecked(self.canvas.layers[layer])
            box.toggled.connect(lambda v,k=layer:self.layer(k,v))
            r.addWidget(box)
        self.button("Effacer",self.clear,r)
        self.button("Superposer",self.overlay,r)
        self.opacity=QSlider(Qt.Horizontal)
        self.opacity.setRange(0,255)
        self.opacity.setValue(180)
        self.opacity.setToolTip("Opacité de la superposition")
        self.opacity.valueChanged.connect(self.opacity_changed)
        r.addWidget(self.opacity)
    def zoom(self,k):
        self.canvas.zoom = min(30,max(.1,self.canvas.zoom*k))
        self.canvas.update()
    def layer(self,k,v):
        self.canvas.layers[k]=v
        self.canvas.update()
    def pick(self,x,y):
        self.coords.setText(f"X {x:.1f} cm  ·  Y {y:.1f} cm")
        self.canvas.marks = [(x,y)]
        self.canvas.update()
    def clear(self):
        self.canvas.marks = []
        self.canvas.overlay = []
        self.canvas.differences = []
        self.canvas.update()
    def opacity_changed(self,value):
        self.canvas.overlay_alpha=value
        self.canvas.update()
    def overlay(self):
        maps=self.c.store.maps()
        names=[m["name"]+" · "+m["id"][:8] for m in maps]
        name,ok=QInputDialog.getItem(self,"Superposer","Carte compatible",names,0,False)
        if not ok: return
        target=maps[names.index(name)]
        active=next(m for m in maps if m["id"]==self.c.map_id)
        if target["frame"]!=active["frame"]: raise ValueError("Repères incompatibles")
        if not self.confirm("Confirmer que le capteur est resté au même emplacement et dans la même orientation ?"): return
        self.canvas.overlay=[(p["x"],p["y"]) for p in self.c.store.points(target["id"]) if p["x"] is not None]
        from core.comparison import compare
        self.canvas.differences=compare(self.c.cache,self.canvas.overlay,active["frame"],target["frame"])
        self.coords.setText(f"{len(self.canvas.differences)} points sans voisin à 5 cm · orange : superposition · rouge : différence")
        self.canvas.update()
    def refresh(self):
        if self.map_key != self.c.map_id:
            self.map_key = self.c.map_id
            self.canvas.overlay=[]
            self.canvas.differences=[]
            self.canvas.marks=[]
        self.canvas.points = self.c.cache
        self.canvas.raw_points = self.c.raw_cache
        self.canvas.grid = self.c.settings.get("grid",True)
        self.canvas.annotations = [a for _,a in self.c.store.annotations(self.c.map_id)]
        self.canvas.update()

class Library(Page):
    def __init__(self,w):
        super().__init__(w)
        self.title("Bibliothèque","Les cartes sont enregistrées dans la base SQLite locale.")
        r = self.row()
        self.search = QLineEdit()
        self.search.setPlaceholderText(self.t("Rechercher"))
        self.search.textChanged.connect(self.fill)
        r.addWidget(self.search)
        self.sort = QComboBox()
        choices(self.sort,["Date","Nom"])
        self.sort.currentTextChanged.connect(self.fill)
        r.addWidget(self.sort)
        self.list = QListWidget()
        self.layout.addWidget(self.list,1)
        preview_row=self.row()
        self.preview=MapCanvas()
        self.preview.setMaximumSize(260,190)
        preview_row.addWidget(self.preview)
        self.meta=QLabel("Sélectionner une carte")
        self.meta.setWordWrap(True)
        preview_row.addWidget(self.meta,1)
        self.list.currentRowChanged.connect(self.preview_map)
        self.keys = []
        r = self.row()
        for name,fn in [("Créer",self.create),("Ouvrir",self.open),("Fermer",self.close_map),("Renommer",self.rename),("Dupliquer",self.duplicate),("Supprimer",self.delete)]:
            self.button(name,fn,r)
        r = self.row()
        for name,fn in [("Exporter",self.export),("Importer",self.import_map),("CSV",self.csv),("PNG",self.png),("JSON",self.metadata)]:
            self.button(name,fn,r)
        self.fill()
    def fill(self,*args):
        if not hasattr(self,"keys"): return
        self.list.clear()
        self.keys=[]
        rows = self.c.store.maps()
        if self.sort.currentData()=="Nom": rows.sort(key=lambda r:r["name"].lower())
        for m in rows:
            if self.search.text().lower() not in m["name"].lower(): continue
            self.keys.append(m["id"])
            self.list.addItem(f"{'● ' if m['id']==self.c.map_id else ''}{m['name']}  ·  {m['modified'][:16]}  ·  {m['sessions']} sessions  ·  {m['measurements']} mesures\n{m['description']}")
    def key(self):
        i = self.list.currentRow()
        if i < 0: raise ValueError("Sélectionner une carte")
        return self.keys[i]
    def preview_map(self,i):
        if i<0 or i>=len(self.keys): return
        key=self.keys[i]
        rows=self.c.store.points(key)
        pts=[(p["x"],p["y"]) for p in rows if p["x"] is not None]
        self.preview.points=pts
        self.preview.annotations=[a for _,a in self.c.store.annotations(key)]
        self.preview.update()
        width=max(x for x,y in pts)-min(x for x,y in pts) if pts else 0
        height=max(y for x,y in pts)-min(y for x,y in pts) if pts else 0
        self.meta.setText(f"{len(pts)} points affichés · dimensions {width:.1f} × {height:.1f} cm\n"
            f"{len(self.c.store.sessions(key))} sessions · unité interne cm")
    def close_map(self):
        if self.key()!=self.c.map_id: return
        others=[m for m in self.c.store.maps() if m["id"]!=self.c.map_id]
        if others: self.c.open_map(others[0]["id"])
        elif self.confirm("Créer une nouvelle carte de travail pour fermer la carte active ?"):
            self.c.open_map(self.c.store.create_map("Carte de travail"))
        self.fill()
    def metadata(self):
        key=self.key()
        path,_=QFileDialog.getSaveFileName(self,"Exporter","carte.json","JSON (*.json)")
        if path:
            data=next(m for m in self.c.store.maps() if m["id"]==key)
            Path(path).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    def create(self):
        name,ok = QInputDialog.getText(self,"Carte","Nom de la carte")
        if ok and name.strip():
            desc,_ = QInputDialog.getText(self,"Carte","Description")
            self.c.open_map(self.c.store.create_map(name,desc))
            self.c.backup_async()
            self.fill()
    def open(self):
        self.c.open_map(self.key())
        self.fill()
        self.win.go(2)
    def rename(self):
        key = self.key()
        name,ok = QInputDialog.getText(self,"Carte","Nouveau nom")
        if ok:
            self.c.store.rename(key,name)
            self.c.backup_async()
            self.fill()
    def duplicate(self):
        key = self.key()
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"copy.zip"
            self.c.store.export_map(key,p)
            self.c.store.import_map(p)
        self.c.backup_async()
        self.fill()
    def delete(self):
        key = self.key()
        if key == self.c.map_id: raise ValueError("Ouvrir une autre carte avant de supprimer la carte active")
        if self.confirm("Supprimer définitivement cette carte ?"):
            self.c.store.delete(key)
            self.c.backup_async()
            self.fill()
    def export(self):
        key = self.key()
        p,_ = QFileDialog.getSaveFileName(self,"Exporter","carte.zip","Archive (*.zip)")
        if p: self.c.store.export_map(key,p)
    def import_map(self):
        p,_ = QFileDialog.getOpenFileName(self,"Importer","","Archive (*.zip)")
        if p:
            self.c.store.import_map(p)
            self.c.backup_async()
            self.fill()
    def csv(self):
        rows = self.c.store.points(self.key(),2147483647)
        p,_ = QFileDialog.getSaveFileName(self,"Exporter","mesures.csv","CSV (*.csv)")
        if p:
            with open(p,"w",newline="",encoding="utf-8-sig") as f:
                out = csv.DictWriter(f,fieldnames=["id","session_id","number","angle","mm","status","x","y","time"])
                out.writeheader()
                out.writerows(rows)
    def png(self):
        key = self.key()
        p,_ = QFileDialog.getSaveFileName(self,"Aperçu","carte.png","PNG (*.png)")
        if p:
            canvas = MapCanvas()
            canvas.resize(900,600)
            canvas.points = [(v["x"],v["y"]) for v in self.c.store.points(key) if v["x"] is not None]
            canvas.annotations = [a for _,a in self.c.store.annotations(key)]
            if not canvas.grab().save(p,"PNG"): raise OSError("Échec PNG")
    def refresh(self):
        pass

class Measures(Page):
    def __init__(self,w):
        super().__init__(w)
        self.title("Mesures","Cliquer sur la carte pour ajouter des sommets ou saisir les coordonnées.")
        self.canvas = MapCanvas()
        self.canvas.snap = True
        self.layout.addWidget(self.canvas,1)
        self.canvas.selected.connect(self.pick)
        r = self.row()
        self.x = QDoubleSpinBox()
        self.y = QDoubleSpinBox()
        for v in (self.x,self.y):
            v.setRange(-100000,100000)
            v.setSuffix(" cm")
            r.addWidget(v)
        self.button("Ajouter",lambda:self.pick(self.x.value(),self.y.value()),r)
        self.kind = QComboBox()
        choices(self.kind,["Segment","Point à l'origine","Point au capteur","Ligne brisée","Polygone","Marqueur"])
        r.addWidget(self.kind)
        self.result = QLabel("—")
        self.result.setWordWrap(True)
        self.layout.addWidget(self.result)
        r = self.row()
        self.button("Calculer",self.calculate,r)
        self.button("Enregistrer",self.save,r)
        self.button("Effacer",self.clear,r)
        self.button("Modifier",self.edit,r)
        self.button("Supprimer",self.delete,r)
        self.saved = QListWidget()
        self.saved.setMaximumHeight(110)
        self.layout.addWidget(self.saved)
        self.ids = []
    def pick(self,x,y):
        self.canvas.marks.append((x,y))
        self.canvas.update()
        self.calculate()
    def calculate(self):
        p = self.canvas.marks
        if not p:
            self.result.setText("—")
            return
        kind = self.kind.currentData()
        if kind in {"Point à l'origine","Point au capteur"}:
            d = segment((0,0),p[-1])[0]
        elif kind == "Polygone":
            if len(p)<3:
                self.result.setText("Ajouter au moins trois sommets")
                return
            area,per = polygon(p)
            self.result.setText(f"Surface {area:.2f} cm² / {area/10000:.4f} m² · Périmètre {per:.2f} cm · {len(p)} sommets")
            return
        elif len(p)>1:
            if kind == "Segment":
                d,dx,dy,a = segment(p[0],p[1])
                self.result.setText(f"{units(d)[0]:.1f} mm · {d:.2f} cm · {d/100:.4f} m · ΔX {dx:.2f} · ΔY {dy:.2f} · {a:.1f}°")
                return
            d = length(p)
        else:
            self.result.setText("Ajouter un second point")
            return
        self.result.setText(f"{d*10:.1f} mm · {d:.2f} cm · {d/100:.4f} m")
    def clear(self):
        self.canvas.marks=[]
        self.canvas.update()
        self.result.setText("—")
    def save(self):
        if not self.canvas.marks: raise ValueError("Aucun point")
        if self.kind.currentData() in {"Segment","Ligne brisée"} and len(self.canvas.marks)<2:
            raise ValueError("Deux points sont nécessaires")
        if self.kind.currentData()=="Polygone": polygon(self.canvas.marks)
        self.calculate()
        name,ok = QInputDialog.getText(self,"Annotation","Nom")
        if ok and name:
            desc,_ = QInputDialog.getText(self,"Annotation","Description")
            self.c.store.annotate(self.c.map_id,{"name":name,"description":desc,"type":self.kind.currentData(),"points":self.canvas.marks,"result":self.result.text()})
            self.c.backup_async()
            self.clear()
            self.fill()
    def fill(self):
        self.saved.clear()
        self.ids=[]
        for key,a in self.c.store.annotations(self.c.map_id):
            self.ids.append(key)
            self.saved.addItem(a.get("name","")+" · "+a.get("result",""))
    def edit(self):
        i = self.saved.currentRow()
        if i<0: raise ValueError("Sélectionner une annotation")
        key = self.ids[i]
        a = dict(self.c.store.annotations(self.c.map_id))[key]
        name,ok = QInputDialog.getText(self,"Annotation","Nom",text=a.get("name",""))
        if ok:
            a["name"]=name
            self.c.store.annotate(self.c.map_id,a,key)
            self.fill()
    def delete(self):
        i = self.saved.currentRow()
        if i>=0 and self.confirm("Supprimer cette annotation ?"):
            self.c.store.remove_annotation(self.ids[i])
            self.fill()
    def refresh(self):
        self.canvas.points=self.c.cache
        self.canvas.annotations=[a for _,a in self.c.store.annotations(self.c.map_id)]
        self.canvas.update()
        if len(self.ids)!=len(self.canvas.annotations): self.fill()
