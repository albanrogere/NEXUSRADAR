"""Liaison série asynchrone. Les événements sont consommés par le thread graphique."""
import queue
import threading
import time
from .protocol import parse, command

class SerialLink:
    def __init__(self):
        self.events = queue.Queue(maxsize=4000)
        self.commands = queue.Queue()
        self.stop_event = threading.Event()
        self.thread = None
    def emit(self, kind, value):
        try:
            self.events.put_nowait((kind,value))
        except queue.Full:
            pass
    def connect(self, port, baud):
        if self.thread and self.thread.is_alive():
            raise RuntimeError("Déconnexion en cours")
        self.stop_event.clear()
        self.commands = queue.Queue()
        self.thread = threading.Thread(target=self._run,args=(port,baud),daemon=True)
        self.thread.start()
    def send(self, name, *args):
        self.commands.put(command(name,*args))
    def disconnect(self):
        self.stop_event.set()
    def _run(self, port, baud):
        try:
            import serial
            with serial.Serial(port,baud,timeout=0.1,write_timeout=1) as ser:
                self.emit("connected",port)
                buffer = bytearray()
                while not self.stop_event.is_set():
                    while True:
                        try: msg = self.commands.get_nowait()
                        except queue.Empty: break
                        ser.write(msg.encode("ascii"))
                    chunk = ser.read(min(ser.in_waiting or 1, 512))
                    for byte in chunk:
                        if byte == 10:
                            line = buffer.decode("ascii",errors="replace").strip()
                            buffer.clear()
                            if not line: continue
                            self.emit("line",line)
                            try: self.emit("message",parse(line))
                            except ValueError as exc: self.emit("error",str(exc))
                        elif len(buffer) < 160:
                            buffer.append(byte)
                        else:
                            buffer.clear()
                            self.emit("error","Ligne trop longue")
        except Exception as exc:
            self.emit("error",str(exc))
        finally:
            self.emit("disconnected",port)

def ports():
    from serial.tools import list_ports
    return [(p.device,p.description) for p in list_ports.comports()]
