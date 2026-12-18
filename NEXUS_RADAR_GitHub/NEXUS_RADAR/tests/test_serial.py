import importlib.util
import queue
import time
import unittest
from unittest.mock import patch

@unittest.skipUnless(importlib.util.find_spec("serial"),"pyserial absent")
class SerialTests(unittest.TestCase):
    def test_worker(self):
        from core.serial_link import SerialLink
        class FakePort:
            def __init__(self):
                self.buf=bytearray()
                self.writes=[]
            def __enter__(self): return self
            def __exit__(self,*args): return False
            @property
            def in_waiting(self): return len(self.buf)
            def write(self,data):
                self.writes.append(data)
                self.buf.extend(b"NXR1,PONG,OK\nNXR1,MEAS,1,90,850,OK\n")
            def read(self,n):
                if not self.buf:
                    time.sleep(.01)
                    return b""
                out=bytes(self.buf[:n])
                del self.buf[:n]
                return out
        fake=FakePort()
        link=SerialLink()
        events=[]
        with patch("serial.Serial",return_value=fake):
            link.connect("TEST",115200)
            try:
                link.send("PING")
                until=time.monotonic()+3
                while time.monotonic()<until:
                    try:
                        event=link.events.get(timeout=.1)
                        events.append(event)
                        if event[0]=="message" and not isinstance(event[1],tuple): break
                    except queue.Empty: pass
            finally:
                link.disconnect()
                link.thread.join(timeout=2)
        self.assertIn(b"NXR1,PING\n",fake.writes)
        self.assertTrue(any(k=="message" and getattr(v,"distance_mm",None)==850 for k,v in events))
