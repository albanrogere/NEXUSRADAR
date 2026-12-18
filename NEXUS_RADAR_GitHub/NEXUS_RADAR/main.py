"""Point d’entrée de NEXUS RADAR."""
import os
import sys
import tempfile
from pathlib import Path
from PySide6.QtCore import QStandardPaths,QTimer
from PySide6.QtWidgets import QApplication,QMessageBox
from PySide6.QtGui import QIcon
from core.store import Store
from core.controller import Controller
from interfaces.main_window import MainWindow

def main():
    app=QApplication(sys.argv)
    app.setApplicationName("NEXUS RADAR")
    smoke="--smoke-test" in sys.argv
    temp=tempfile.TemporaryDirectory() if smoke else None
    resources=Path(getattr(sys,"_MEIPASS",Path(__file__).resolve().parent))
    icon=resources/"assets"/"nexus.png"
    if icon.exists(): app.setWindowIcon(QIcon(str(icon)))
    root=Path(temp.name if temp else os.environ.get("NEXUS_DATA_DIR") or QStandardPaths.writableLocation(QStandardPaths.AppDataLocation))
    try:
        store=Store(root/"nexus.sqlite")
    except Exception as exc:
        QMessageBox.critical(None,"NEXUS RADAR",f"Impossible d’ouvrir la base : {exc}")
        return 1
    controller=Controller(store)
    window=MainWindow(controller)
    window.show()
    if smoke:
        def verify():
            try:
                controller.start("Simulation")
                controller.next_sim=0
                controller.tick()
                for i in range(10):
                    window.go(i)
                    app.processEvents()
                window.close()
                app.exit(0)
            except Exception:
                window.close()
                app.exit(1)
        QTimer.singleShot(0,verify)
    try:
        return app.exec()
    finally:
        store.close()
        if temp: temp.cleanup()

if __name__=="__main__":
    sys.exit(main())
