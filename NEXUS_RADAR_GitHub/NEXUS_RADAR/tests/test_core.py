import tempfile
import unittest
import zipfile
import json
import subprocess
import sys
from pathlib import Path
from core.geometry import polar_to_cartesian,segment,polygon,units,length
from core.protocol import parse,command,Measurement
from core.store import Store
from core.calibration import validate,reference_correction
from core.simulation import Simulator,ray_distance
from core.comparison import compare

class GeometryTests(unittest.TestCase):
    def test_polar(self):
        x,y=polar_to_cartesian(90,850)
        self.assertAlmostEqual(x,0)
        self.assertAlmostEqual(y,85)
        with self.assertRaises(ValueError): polar_to_cartesian(181,10)
    def test_segment(self):
        d,dx,dy,a=segment((100,50),(400,250))
        self.assertAlmostEqual(d,360.5551275,places=5)
        self.assertEqual((dx,dy),(300,200))
        self.assertEqual(units(100),(1000,100,1))
    def test_polygon(self):
        self.assertEqual(polygon([(0,0),(4,0),(4,3),(0,3)]),(12,14))
        with self.assertRaises(ValueError): polygon([(0,0),(2,2),(0,2),(2,0)])
        self.assertEqual(length([(0,0),(3,4),(3,8)]),9)

class ProtocolTests(unittest.TestCase):
    def test_messages(self):
        self.assertEqual(parse("NXR1,MEAS,125,90,850,OK\n"),Measurement(125,90,850,"OK"))
        self.assertEqual(parse("NXR1,MEAS,126,91,-1,NO_ECHO").status,"NO_ECHO")
        self.assertEqual(parse("NXR1,PONG,OK"),("PONG","OK"))
        for s in ["NXR1,MEAS,1,90,0,OK","NXR1,MEAS,1,181,100,OK","bad","NXR1,MEAS,1,0,0,NO_ECHO"]:
            with self.assertRaises(ValueError): parse(s)
    def test_commands(self):
        self.assertEqual(command("SET_ANGLE_RANGE",10,170),"NXR1,SET_ANGLE_RANGE,10,170\n")
        with self.assertRaises(ValueError): command("SET_SPEED",0)

class StorageTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)
        self.store=Store(self.path/"test.sqlite")
    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()
    def test_roundtrip(self):
        key=self.store.create_map("Essai","Description")
        sid=self.store.start_session(key,"Simulation",{})
        m=Measurement(1,90,850,"OK")
        self.assertTrue(self.store.add_measurement(sid,m,{}))
        self.assertFalse(self.store.add_measurement(sid,m,{}))
        self.store.add_measurement(sid,Measurement(2,91,-1,"NO_ECHO"),{})
        self.store.end_session(sid)
        self.store.annotate(key,{"name":"Repère","points":[[1,2]]})
        archive=self.path/"map.zip"
        self.store.export_map(key,archive)
        other=self.store.import_map(archive)
        self.assertNotEqual(key,other)
        self.assertEqual(len(self.store.points(other)),2)
        self.assertEqual(len(self.store.annotations(other)),1)
        self.assertIsNone(self.store.points(other)[1]["x"])
        self.store.close()
        self.store=Store(self.path/"test.sqlite")
        self.assertEqual(len(self.store.points(key)),2)
        self.store.backup(self.path/"backup.sqlite")
        with self.assertRaises(FileExistsError): self.store.backup(self.path/"backup.sqlite")
    def test_invalid_archive(self):
        with zipfile.ZipFile(self.path/"bad.zip","w") as z:
            z.writestr("map.json",json.dumps({"version":999}))
        with self.assertRaises(ValueError): self.store.import_map(self.path/"bad.zip")
    def test_settings_profiles(self):
        self.store.set_setting("unit","m")
        self.store.profile("A",{"angle_offset":1})
        self.assertEqual(self.store.setting("unit"),"m")
        self.assertEqual(self.store.profiles()["A"]["angle_offset"],1)
    def test_backup_restore(self):
        key=self.store.create_map("Copie")
        dest=self.path/"restored.sqlite"
        self.store.backup(dest)
        restored=Store(dest)
        try:
            self.assertEqual(restored.maps()[0]["id"],key)
        finally:
            restored.close()
    def test_unexpected_exit(self):
        path=self.path/"crash.sqlite"
        code="from core.store import Store; import os,sys; s=Store(sys.argv[1]); s.create_map('Persistée'); os._exit(0)"
        subprocess.run([sys.executable,"-c",code,str(path)],check=True)
        recovered=Store(path)
        try:
            self.assertEqual(recovered.maps()[0]["name"],"Persistée")
        finally:
            recovered.close()

class OtherTests(unittest.TestCase):
    def test_calibration(self):
        self.assertEqual(reference_correction(90,100),10)
        self.assertEqual(validate({})["max_mm"],4000)
        with self.assertRaises(ValueError): validate({"angle_min":100,"angle_max":90})
    def test_simulation(self):
        self.assertAlmostEqual(ray_distance(90,[{"type":"circle","x":0,"y":100,"r":10}]),90)
        sim=Simulator(seed=42)
        samples=[sim.step(10,12) for _ in range(10)]
        self.assertTrue(all(10<=m.angle<=12 for m in samples))
    def test_compare(self):
        self.assertEqual(compare([(0,0),(20,0)],[(1,0)],"a","a",5),[(20,0)])
        with self.assertRaises(ValueError): compare([],[],"a","b")

if __name__=="__main__":
    unittest.main()
