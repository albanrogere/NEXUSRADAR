import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
try:
    from PySide6.QtWidgets import QApplication
    import pyqtgraph
    AVAILABLE=True
except ImportError:
    AVAILABLE=False

@unittest.skipUnless(AVAILABLE,"Dépendances graphiques absentes")
class WindowTests(unittest.TestCase):
    def test_navigation_and_simulation(self):
        from core.store import Store
        from core.controller import Controller
        from interfaces.main_window import MainWindow
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as d:
            store=Store(Path(d)/"test.sqlite")
            c=Controller(store)
            win=MainWindow(c)
            win.show()
            app.processEvents()
            try:
                c.start("Simulation")
                for _ in range(5):
                    c.next_sim=0
                    c.tick()
                self.assertEqual(c.count,5)
                c.next_sim=float("inf")
                for i in range(10):
                    win.go(i)
                    app.processEvents()
                    self.assertFalse(win.grab().isNull())
                c.pause()
                self.assertEqual(c.mode,"Pause")
                c.start("Simulation")
                c.stop()
                self.assertEqual(len(store.points(c.map_id)),5)
                c.settings["language"]="English"
                win.rebuild()
                win.go(1)
                win.pages[1].mode.setCurrentIndex(2)
                self.assertEqual(win.pages[1].radar.mode,"Numérique")
                win.go(4)
                win.pages[4].pick(0,0)
                win.pages[4].pick(3,4)
                self.assertIn("5.00 cm",win.pages[4].result.text())
            finally:
                win.close()
                app.processEvents()
                store.close()
