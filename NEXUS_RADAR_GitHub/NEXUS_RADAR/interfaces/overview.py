from PySide6.QtWidgets import QLabel,QComboBox,QSpinBox,QCheckBox,QLineEdit,QFormLayout,QPlainTextEdit,QGroupBox,QGridLayout,QHBoxLayout,QVBoxLayout
from .base import Page,choices
from widgets.canvas import Radar,MapCanvas
from core.serial_link import ports
from core.calibration import validate

class Dashboard(Page):
    def __init__(self,w):
        super().__init__(w)
        self.title("Tableau de bord","BLACK / GREEN TECHNICAL SYSTEM   ·   NEXUS RADAR")
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.layout.addWidget(self.status)
        row = self.row()
        self.radar = Radar()
        self.map = MapCanvas()
        row.addWidget(self.radar)
        row.addWidget(self.map)
        r = self.row()
        for name,index in [("Radar direct",1),("Éditeur de carte",2),("Matériel",5),("Simulation",8)]:
            self.button(name,lambda i=index:w.go(i),r)
        self.history = QLabel()
        self.history.setWordWrap(True)
        self.layout.addWidget(self.history)
        self.layout.addStretch()
    def refresh(self):
        c = self.c
        d = c.format_distance(c.distance)
        mins = "—" if c.minimum is None else f"{c.minimum:.1f}"
        maxs = "—" if c.maximum is None else f"{c.maximum:.1f}"
        import time
        elapsed=int(time.monotonic()-c.started) if c.sid and c.started else 0
        sensor=c.sensor_status if c.mode=="Arduino" else "—"
        self.status.setText(f"{self.t('État du système')}  ·  {c.mode}  |  Arduino : {c.connected or 'déconnecté'}\n"
          f"HC-SR04 : {sensor or '—'}  |  SG90 : sans retour de position  |  Angle : {c.angle}°  |  Distance : {d}\n"
          f"Durée : {elapsed//3600:02}:{elapsed//60%60:02}:{elapsed%60:02}  |  "
          f"Balayages : {c.sweeps}  |  Mesures : {c.count}  |  Min / max : {mins} / {maxs} cm  |  Dernière activité : {c.last or '—'}")
        self.radar.update_data(c.angle,list(c.history))
        self.map.points = c.cache
        self.map.update()
        sessions = c.store.sessions(c.map_id)[:4]
        self.history.setText(self.t("Historique")+"  ·  "+"  |  ".join(s["started"][:16]+" "+s["source"] for s in sessions)
          +"\n"+self.t("Notifications")+"  ·  "+(c.log[-1] if c.log else "—"))

class Live(Page):
    def __init__(self,w):
        super().__init__(w)
        self.title("Radar direct","Les points proviennent de la session active. La simulation est signalée dans la barre d’état.")
        self.radar = Radar()
        self.layout.addWidget(self.radar,1)
        self.details = QLabel()
        self.layout.addWidget(self.details)
        r = self.row()
        self.button("Démarrer",lambda:self.c.start(self.c.paused_source or ("Arduino" if self.c.connected else "Simulation")),r)
        self.button("Pause",self.c.pause,r)
        self.button("Arrêter",self.c.stop,r)
        self.button("Réinitialiser",self.reset,r)
        r = self.row()
        self.mode = QComboBox()
        choices(self.mode,["Persistance","Classique","Numérique","Technique"])
        self.mode.currentIndexChanged.connect(lambda _:self.change_mode(self.mode.currentData()))
        r.addWidget(self.mode)
        self.scale = QSpinBox()
        self.scale.setRange(50,400)
        self.scale.setValue(400)
        self.scale.setSuffix(" cm")
        self.scale.valueChanged.connect(self.set_scale)
        r.addWidget(self.scale)
        self.coords = QCheckBox(self.t("Coordonnées"))
        self.coords.setChecked(True)
        self.coords.toggled.connect(self.set_coords)
        r.addWidget(self.coords)
    def change_mode(self,s):
        self.radar.mode = s
        self.radar.setVisible(s != "Numérique")
        self.radar.update()
    def set_scale(self,v):
        self.radar.scale = v
        self.radar.update()
    def set_coords(self,v):
        self.radar.coordinates = v
        self.radar.update()
    def reset(self):
        self.c.history.clear()
        self.radar.update_data(self.c.angle,[])
    def refresh(self):
        c = self.c
        self.radar.update_data(c.angle,list(c.history))
        hz = (len(c.times)-1)/(c.times[-1]-c.times[0]) if len(c.times)>1 and c.times[-1]>c.times[0] else 0
        d = c.format_distance(c.distance)
        self.details.setText(f"{c.mode}  |  {c.angle}°  |  {d}  |  {c.count} mesures  |  {hz:.1f} Hz  |  {c.connected or 'sans port'}"
          + (f"\nDernière réception : {c.last or '—'} · Balayages : {c.sweeps}" if self.radar.mode=="Technique" else ""))

class Hardware(Page):
    def __init__(self,w):
        super().__init__(w)
        self.title("Matériel","Arduino Uno / Nano · HC-SR04 · SG90")
        r = self.row()
        self.port = QComboBox()
        self.port.setEditable(True)
        r.addWidget(self.port)
        self.baud = QComboBox()
        self.baud.addItems(["9600","57600","115200"])
        self.baud.setCurrentText(str(self.c.settings.get("baud",115200)))
        r.addWidget(self.baud)
        self.button("Actualiser",self.scan,r)
        self.button("Connexion",self.connect,r)
        self.button("Déconnexion",self.c.link.disconnect,r)
        self.button("Reconnecter",self.reconnect,r)
        r = self.row()
        self.button("Diagnostic",lambda:self.send("STATUS"),r)
        self.button("Test de réception",lambda:self.send("PING"),r)
        self.layout.addWidget(QLabel(self.t("Console série")))
        self.console = QPlainTextEdit()
        self.console.setReadOnly(True)
        self.layout.addWidget(self.console,1)
        r = self.row()
        self.button("Copier",lambda:__import__("PySide6.QtWidgets",fromlist=["QApplication"]).QApplication.clipboard().setText(self.console.toPlainText()),r)
        self.button("Enregistrer",self.save,r)
        self.scan()
    def scan(self):
        old = self.port.currentText() or self.c.settings.get("port","")
        self.port.clear()
        for name,desc in ports(): self.port.addItem(name,desc)
        if old: self.port.setCurrentText(old)
    def connect(self):
        port = self.port.currentText().strip()
        if not port: raise ValueError("Sélectionner un port")
        self.c.link.connect(port,int(self.baud.currentText()))
    def send(self,name):
        if not self.c.connected: raise ValueError("Aucun port connecté")
        self.c.link.send(name)
    def reconnect(self):
        from PySide6.QtCore import QTimer
        import time
        self.c.link.disconnect()
        deadline=time.monotonic()+3
        def wait():
            if self.c.link.thread and self.c.link.thread.is_alive():
                if time.monotonic()<deadline: QTimer.singleShot(100,wait)
                else: self.c.notify("Déconnexion toujours en cours")
            else: self.win.run(self.connect)
        QTimer.singleShot(100,wait)
    def save(self):
        from PySide6.QtWidgets import QFileDialog
        path,_ = QFileDialog.getSaveFileName(self,"Journal","nexus-log.txt","Texte (*.txt)")
        if path:
            from pathlib import Path
            Path(path).write_text(self.console.toPlainText(),encoding="utf-8")
    def refresh(self):
        text = "\n".join(self.c.log)
        if self.console.toPlainText()!=text:
            self.console.setPlainText(text)
            bar = self.console.verticalScrollBar()
            bar.setValue(bar.maximum())

class Settings(Page):
    def __init__(self,w):
        super().__init__(w)
        self.title("Paramètres")
        form = QFormLayout()
        self.layout.addLayout(form)
        self.fields = {}
        def add(key,label,widget):
            self.fields[key] = widget
            form.addRow(self.t(label),widget)
        for key,label,items in [("language","Langue",["Français","English"]),("unit","Unités",["cm","m","mm"]),("theme","Thème",["Sombre","Contraste élevé"]),("baud","Débit",["9600","57600","115200"])]:
            a = QComboBox()
            a.addItems(items)
            a.setCurrentText(str(self.c.settings.get(key,items[0])))
            add(key,label,a)
        for key,label in [("port","Port par défaut"),("backup_dir","Dossier de sauvegarde")]:
            add(key,label,QLineEdit(str(self.c.settings.get(key,""))))
        a = QSpinBox()
        a.setRange(50,1000)
        a.setValue(self.c.settings.get("refresh",100))
        add("refresh","Actualisation (ms)",a)
        for key,label in [("autosave","Sauvegarde automatique"),("grid","Grille")]:
            a = QCheckBox()
            a.setChecked(self.c.settings.get(key,True))
            add(key,label,a)
        self.button("Enregistrer",self.save)
        self.layout.addStretch()
    def save(self):
        for k,v in self.fields.items():
            value = v.currentText() if isinstance(v,QComboBox) else v.text() if isinstance(v,QLineEdit) else v.value() if isinstance(v,QSpinBox) else v.isChecked()
            self.c.settings[k] = int(value) if k=="baud" else value
        self.c.save_settings()
        self.c.notify("Paramètres enregistrés")
        self.win.rebuild()
