from PySide6.QtCore import Qt, Signal, QPointF
from PySide6.QtGui import QPainter, QColor, QPen, QPolygonF, QPixmap
from PySide6.QtWidgets import QWidget
import math

GREEN = QColor("#00FF75")
GRID = QColor("#123B27")
TEXT = QColor("#75847A")

class Radar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.angle = 90
        self.scale = 400
        self.points = []
        self.mode = "Persistance"
        self.coordinates = True
        self._grid_key = None
        self._grid_pixmap = None
        self.setMinimumSize(250,160)
    def update_data(self, angle, points):
        self.angle, self.points = angle, points[-800:]
        self.update()
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#080B0A"))
        origin = QPointF(self.width()/2, self.height()-22)
        r = min(self.width()/2-25, self.height()-36)
        if r <= 0: return
        def pos(a,d):
            t = math.radians(a)
            return QPointF(origin.x()+r*d/self.scale*math.cos(t),origin.y()-r*d/self.scale*math.sin(t))
        key=(self.width(),self.height(),self.scale,self.coordinates)
        if key!=self._grid_key:
            grid=QPixmap(self.size())
            grid.fill(QColor("#080B0A"))
            g=QPainter(grid)
            g.setRenderHint(QPainter.Antialiasing)
            g.setPen(QPen(GRID,1))
            for fraction in (.25,.5,.75,1):
                radius = r*fraction
                g.drawArc(int(origin.x()-radius),int(origin.y()-radius),int(2*radius),int(2*radius),0,180*16)
            for a in range(0,181,30):
                g.drawLine(origin,pos(a,self.scale))
                if self.coordinates:
                    g.setPen(TEXT)
                    g.drawText(pos(a,self.scale*1.04), str(a))
                    g.setPen(QPen(GRID,1))
            if self.coordinates:
                g.setPen(TEXT)
                for f in (.25,.5,.75,1):
                    q = pos(90,self.scale*f)
                    g.drawText(QPointF(q.x()+4,q.y()+12),f"{self.scale*f:g} cm")
            g.end()
            self._grid_key,self._grid_pixmap=key,grid
        p.drawPixmap(0,0,self._grid_pixmap)
        p.setPen(QPen(GREEN,2))
        p.drawLine(origin,pos(self.angle,self.scale))
        points = self.points if self.mode in {"Persistance","Technique"} else self.points[-1:]
        for item in points:
            a,d = item
            if 0 <= a <= 180 and 0 < d <= self.scale:
                p.drawEllipse(pos(a,d),3,3)
        p.end()

class MapCanvas(QWidget):
    selected = Signal(float,float)
    def __init__(self,parent=None):
        super().__init__(parent)
        self.points = []
        self.raw_points = []
        self.overlay = []
        self.differences = []
        self.overlay_alpha = 180
        self.marks = []
        self.annotations = []
        self.zoom = 1.0
        self.center = (0.,100.)
        self.drag = None
        self.layers = {"Mesures":True,"Brutes":False,"Annotations":True,"Repères":True,"Trajets":True}
        self.grid = True
        self.snap = False
        self.setMinimumSize(250,180)
    def factor(self):
        return min(self.width()/600,self.height()/400)*self.zoom
    def screen(self,x,y):
        f = self.factor()
        return QPointF(self.width()/2+(x-self.center[0])*f,self.height()/2-(y-self.center[1])*f)
    def world(self,p):
        f = self.factor()
        return (self.center[0]+(p.x()-self.width()/2)/f,self.center[1]-(p.y()-self.height()/2)/f)
    def reset_view(self):
        self.zoom, self.center = 1., (0.,100.)
        self.update()
    def wheelEvent(self,e):
        self.zoom = max(.1,min(30,self.zoom*(1.2 if e.angleDelta().y()>0 else 1/1.2)))
        self.update()
    def mousePressEvent(self,e):
        if e.button() == Qt.RightButton:
            self.drag = e.position()
        elif e.button() == Qt.LeftButton:
            point=self.world(e.position())
            if self.snap and self.points:
                nearest=min(self.points,key=lambda v:(self.screen(*v)-e.position()).manhattanLength())
                if (self.screen(*nearest)-e.position()).manhattanLength()<14:
                    point=nearest
            self.selected.emit(*point)
    def mouseMoveEvent(self,e):
        if self.drag is not None:
            delta = e.position()-self.drag
            f = self.factor()
            self.center = (self.center[0]-delta.x()/f,self.center[1]+delta.y()/f)
            self.drag = e.position()
            self.update()
    def mouseReleaseEvent(self,e):
        self.drag = None
    def paintEvent(self,e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(),QColor("#080B0A"))
        step = 50
        while step*self.factor()<22: step *= 2
        while step*self.factor()>100: step /= 2
        x0,y1 = self.world(QPointF(0,0))
        x1,y0 = self.world(QPointF(self.width(),self.height()))
        p.setPen(QPen(GRID,1))
        if self.grid:
            for i in range(math.ceil(x0/step),math.floor(x1/step)+1):
                x = i*step
                p.drawLine(self.screen(x,y0),self.screen(x,y1))
            for i in range(math.ceil(y0/step),math.floor(y1/step)+1):
                y = i*step
                p.drawLine(self.screen(x0,y),self.screen(x1,y))
        p.setPen(QPen(TEXT,1))
        p.drawLine(self.screen(0,y0),self.screen(0,y1))
        p.drawLine(self.screen(x0,0),self.screen(x1,0))
        if self.layers["Mesures"]:
            p.setPen(QPen(GREEN,3))
            if self.points:
                p.drawPoints(QPolygonF([self.screen(x,y) for x,y in self.points]))
        if self.layers["Brutes"]:
            p.setPen(QPen(QColor("#75847A"),3))
            for x,y in self.raw_points:
                p.drawPoint(self.screen(x,y))
        overlay_color=QColor("#FFD166")
        overlay_color.setAlpha(self.overlay_alpha)
        p.setPen(QPen(overlay_color,3))
        for x,y in self.overlay:
            p.drawPoint(self.screen(x,y))
        p.setPen(QPen(QColor("#FF8066"),4))
        for x,y in self.differences:
            p.drawPoint(self.screen(x,y))
        if self.layers["Annotations"]:
            p.setPen(QPen(QColor("#E7F0EA"),2))
            for a in self.annotations:
                if a.get("type")=="Marqueur" and not self.layers["Repères"]: continue
                if a.get("type")=="Ligne brisée" and not self.layers["Trajets"]: continue
                pts = [self.screen(*v) for v in a.get("points",[])]
                if len(pts)>1:
                    p.drawPolyline(QPolygonF(pts))
                    if a.get("type") == "Polygone": p.drawLine(pts[-1],pts[0])
                if pts: p.drawText(pts[0],a.get("name",""))
        p.setPen(QPen(QColor("#FFD166"),3))
        pts = [self.screen(*v) for v in self.marks]
        for q in pts: p.drawEllipse(q,5,5)
        if len(pts)>1: p.drawPolyline(QPolygonF(pts))
        p.setPen(TEXT)
        p.drawText(8,18,f"Grille {step:g} cm | clic droit : déplacer | molette : zoom")
        p.end()
