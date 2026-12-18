from PySide6.QtCore import QTimer,Qt
from PySide6.QtWidgets import (QMainWindow,QWidget,QHBoxLayout,QVBoxLayout,QLabel,QPushButton,QStackedWidget,
                               QScrollArea,QMessageBox,QFrame)
from .base import EN,translate_tree
from .overview import Dashboard,Live,Hardware,Settings
from .maps import Builder,Library,Measures
from .advanced import Calibration,Data,Simulation

NAMES=["Tableau de bord","Radar direct","Éditeur de carte","Bibliothèque","Mesures","Matériel",
       "Calibration","Données","Simulation","Paramètres"]
PAGES=[Dashboard,Live,Builder,Library,Measures,Hardware,Calibration,Data,Simulation,Settings]
STYLE="""
QWidget { background:#101512; color:#E7F0EA; font-family:'Segoe UI','Arial'; font-size:13px; }
QMainWindow, QStackedWidget { background:#080B0A; }
QLabel#title { font-size:25px; font-weight:600; color:#00FF75; }
QLabel#brand { font-size:20px; font-weight:700; color:#00FF75; }
QLabel#muted { color:#91A396; }
QLabel#status { background:#123B27; padding:8px; color:#E7F0EA; }
QPushButton, QComboBox, QLineEdit, QSpinBox, QDoubleSpinBox, QPlainTextEdit, QListWidget {
 border:1px solid #28533A; border-radius:5px; padding:6px; selection-background-color:#126338;
}
QPushButton:hover { border-color:#00FF75; color:#00FF75; }
QPushButton:pressed, QPushButton:checked { background:#123B27; color:#00FF75; }
QPushButton#nav { text-align:left; padding:9px; border:1px solid transparent; }
QPushButton#nav:checked { border:1px solid #00B85C; }
QScrollArea { border:0px; }
"""

class MainWindow(QMainWindow):
    def __init__(self,controller):
        super().__init__()
        self.c=controller
        self.setWindowTitle("NEXUS RADAR")
        self.resize(1180,760)
        self.setMinimumSize(760,520)
        root=QWidget()
        self.setCentralWidget(root)
        outer=QVBoxLayout(root)
        outer.setContentsMargins(0,0,0,0)
        outer.setSpacing(0)
        self.top=QLabel("  NEXUS RADAR   /   BLACK · GREEN TECHNICAL SYSTEM")
        self.top.setObjectName("status")
        outer.addWidget(self.top)
        body=QHBoxLayout()
        body.setSpacing(0)
        outer.addLayout(body,1)
        side=QWidget()
        side.setMaximumWidth(195)
        sl=QVBoxLayout(side)
        brand=QLabel("NEXUS / 01")
        brand.setObjectName("brand")
        sl.addWidget(brand)
        self.buttons=[]
        for i,name in enumerate(NAMES):
            b=QPushButton()
            b.setObjectName("nav")
            b.setCheckable(True)
            b.clicked.connect(lambda checked=False,n=i:self.go(n))
            sl.addWidget(b)
            self.buttons.append(b)
        sl.addStretch()
        scroll=QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(side)
        scroll.setMaximumWidth(205)
        scroll.setMinimumWidth(170)
        body.addWidget(scroll)
        self.stack=QStackedWidget()
        body.addWidget(self.stack,1)
        self.status=QLabel()
        self.status.setObjectName("status")
        outer.addWidget(self.status)
        self.pages=[]
        self.index=0
        self.rebuild()
        self.refresh_timer=QTimer(self)
        self.refresh_timer.timeout.connect(self.refresh)
        self.refresh_timer.start(self.c.settings.get("refresh",100))
    def rebuild(self):
        index=self.index
        while self.stack.count():
            w=self.stack.widget(0)
            self.stack.removeWidget(w)
            w.deleteLater()
        self.pages=[]
        for cls in PAGES:
            p=cls(self)
            if self.c.settings.get("language")=="English": translate_tree(p)
            self.pages.append(p)
            self.stack.addWidget(p)
        en=self.c.settings.get("language")=="English"
        for i,b in enumerate(self.buttons):
            b.setText(f"{i+1:02}  "+(EN.get(NAMES[i],NAMES[i]) if en else NAMES[i]))
        style=STYLE
        if self.c.settings.get("theme")=="Contraste élevé":
            style=style.replace("#75847A","#C5D8C8").replace("#28533A","#00B85C").replace("#101512","#080B0A")
        self.setStyleSheet(style)
        if hasattr(self,"refresh_timer"):
            self.refresh_timer.setInterval(self.c.settings.get("refresh",100))
        self.go(index)
    def go(self,i):
        self.index=i
        self.stack.setCurrentIndex(i)
        for n,b in enumerate(self.buttons): b.setChecked(n==i)
        if self.pages:
            p=self.pages[i]
            if hasattr(p,"fill") and isinstance(p,Data): self.run(p.fill)
        self.refresh()
    def refresh(self):
        c=self.c
        name=next((m["name"] for m in c.store.maps() if m["id"]==c.map_id),"—")
        self.status.setText(f"  ●  {c.mode}   |   Arduino : {c.connected or 'déconnecté'}   |   {name}   |   {c.log[-1] if c.log else 'Prêt'}")
        if self.pages:
            self.run(self.pages[self.index].refresh,quiet=True)
    def run(self,fn,quiet=False):
        try: return fn()
        except Exception as exc:
            self.c.notify("Erreur · "+str(exc))
            if not quiet: QMessageBox.warning(self,"NEXUS RADAR",str(exc))
    def closeEvent(self,event):
        self.refresh_timer.stop()
        self.c.shutdown()
        event.accept()
