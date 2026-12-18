from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QFormLayout,QMessageBox
from PySide6.QtCore import Qt

EN = {
"Tableau de bord":"Dashboard","Radar direct":"Live radar","Éditeur de carte":"Map builder",
"Bibliothèque":"Map library","Mesures":"Measurements","Matériel":"Hardware","Calibration":"Calibration",
"Données":"Data center","Simulation":"Simulation","Paramètres":"Settings","Démarrer":"Start","Arrêter":"Stop",
"Connexion":"Connect","Déconnexion":"Disconnect","Actualiser":"Refresh","Enregistrer":"Save","Ouvrir":"Open",
"Créer":"Create","Supprimer":"Delete","Exporter":"Export","Importer":"Import","Nom":"Name","Description":"Description",
"État du système":"System status","Langue":"Language","Unités":"Units","Thème":"Theme","Port par défaut":"Default port",
"Débit":"Baud rate","Actualisation (ms)":"Refresh (ms)","Dossier de sauvegarde":"Backup folder","Sauvegarde automatique":"Automatic backup",
"Grille":"Grid","Mode":"Mode","Distance":"Distance","Angle":"Angle","Mesures reçues":"Measurements received",
"Port série":"Serial port","Source":"Source","Carte active":"Active map","Historique":"History","Notifications":"Notifications",
"Coordonnées":"Coordinates","Réinitialiser":"Reset","Échelle":"Scale","Persistance":"Persistence","Classique":"Classic",
"Numérique":"Digital","Technique":"Technical","Zoom +":"Zoom in","Zoom −":"Zoom out","Centrer":"Center",
"Profil":"Profile","Appliquer":"Apply","Rechercher":"Search","Renommer":"Rename","Dupliquer":"Duplicate",
"Fermer":"Close","Ajouter":"Add","Modifier":"Edit","Effacer":"Clear","Console série":"Serial console",
"Diagnostic":"Diagnostics","Copier":"Copy","Journal":"Log","Référence (mm)":"Reference (mm)",
"Mesuré (mm)":"Measured (mm)","Calculer":"Calculate","Comparer":"Compare","Session":"Session",
"Carte":"Map","Type":"Type","Point A":"Point A","Point B":"Point B","Limites":"Limits","Réinitialiser la vue":"Reset view"
}

EN.update({
"Mesures":"Measurements","Brutes":"Raw","Annotations":"Annotations","Repères":"Markers","Trajets":"Paths",
"Superposer":"Overlay","Test de réception":"Reception test","Pause":"Pause","Appliquer":"Apply",
"Reconnecter":"Reconnect",
"Assistant de référence":"Reference assistant","Carte active":"Active map","Toutes":"All",
"Toutes les sessions":"All sessions","Temps relatif (s)":"Relative time (s)","Angle (°)":"Angle (°)",
"Répartition":"Distribution","Sessions":"Sessions","Index":"Index","Date":"Date",
"Angle minimal (°)":"Minimum angle (°)","Angle maximal (°)":"Maximum angle (°)",
"Stabilisation / pas (ms)":"Settling / step (ms)","Distance minimale (mm)":"Minimum distance (mm)",
"Distance maximale (mm)":"Maximum distance (mm)","Décalage angulaire (°)":"Angular offset (°)",
"Correction distance (mm)":"Distance correction (mm)","Contraste élevé":"High contrast","Sombre":"Dark",
"Persistance":"Persistence","Classique":"Classic","Numérique":"Digital","Technique":"Technical",
"Segment":"Segment","Point à l'origine":"Point to origin","Ligne brisée":"Polyline","Polygone":"Polygon",
"Marqueur":"Marker","Sélectionner une carte":"Select a map",
"Point au capteur":"Point to sensor","Tous":"All","Mur":"Wall","Rectangle":"Rectangle",
"Cercle":"Circle","Pièce":"Room","Couloir":"Corridor",
"Les corrections sont figées dans chaque nouvelle session.":"Corrections are fixed for each new session.",
"Analyse des mesures enregistrées pour la carte sélectionnée.":"Analysis of measurements for the selected map.",
"Environnement virtuel en cm. Les mesures sont marquées Simulation.":"Virtual environment in cm. Measurements are marked Simulation.",
"Les cartes sont enregistrées dans la base SQLite locale.":"Maps are stored in the local SQLite database.",
"Origine au capteur · X vers la droite · Y vers le haut · coordonnées en cm":"Sensor origin · X right · Y up · coordinates in cm",
"Cliquer sur la carte pour ajouter des sommets ou saisir les coordonnées.":"Click the map to add vertices or enter coordinates.",
"Les points proviennent de la session active. La simulation est signalée dans la barre d’état.":"Points come from the active session. The status bar identifies simulation."
})

def translate_tree(widget):
    from PySide6.QtWidgets import QLabel,QPushButton,QCheckBox
    for cls in (QLabel,QPushButton,QCheckBox):
        for child in widget.findChildren(cls):
            text=child.text()
            if text in EN: child.setText(EN[text])
    from PySide6.QtWidgets import QComboBox
    for combo in widget.findChildren(QComboBox):
        if combo.property("translateOptions"):
            for i in range(combo.count()):
                text=combo.itemData(i)
                combo.setItemText(i,EN.get(text,text))

def choices(combo,items):
    combo.setProperty("translateOptions",True)
    for text in items: combo.addItem(text,text)

class Page(QWidget):
    def __init__(self,window):
        super().__init__()
        self.win, self.c = window,window.c
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(22,18,22,18)
        self.layout.setSpacing(12)
    def t(self,s):
        return EN.get(s,s) if self.c.settings.get("language") == "English" else s
    def title(self,s,sub=""):
        label = QLabel(self.t(s))
        label.setObjectName("title")
        self.layout.addWidget(label)
        if sub:
            l = QLabel(sub)
            l.setObjectName("muted")
            l.setWordWrap(True)
            self.layout.addWidget(l)
    def button(self,s,fn,row=None):
        b = QPushButton(self.t(s))
        b.clicked.connect(lambda checked=False: self.win.run(fn))
        (row or self.layout).addWidget(b)
        return b
    def row(self):
        r = QHBoxLayout()
        self.layout.addLayout(r)
        return r
    def refresh(self):
        pass
    def info(self,s):
        QMessageBox.information(self,self.t("NEXUS RADAR"),str(s))
    def confirm(self,s):
        return QMessageBox.question(self,"NEXUS RADAR",s) == QMessageBox.Yes
