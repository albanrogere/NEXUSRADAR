"""Essai manuel du port réel. Lancer depuis la racine du projet."""
import argparse
import time
from core.serial_link import SerialLink
import queue

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("port",help="Par exemple COM3 ou /dev/ttyACM0")
    parser.add_argument("--scan",action="store_true",help="Démarrer le mouvement pendant le test")
    args=parser.parse_args()
    link=SerialLink()
    link.connect(args.port,115200)
    connected=False
    started=time.monotonic()
    try:
        while time.monotonic()-started < 8:
            try: kind,value=link.events.get(timeout=.2)
            except queue.Empty: continue
            print(kind,value)
            if kind=="connected":
                connected=True
                time.sleep(2)  # Le Uno peut redémarrer à l’ouverture du port.
                link.send("PING")
                link.send("STATUS")
                if args.scan: link.send("START")
            if kind=="disconnected": break
    finally:
        if connected:
            link.send("STOP")
            time.sleep(.3)
        link.disconnect()
        if link.thread: link.thread.join(timeout=2)

if __name__=="__main__":
    main()
