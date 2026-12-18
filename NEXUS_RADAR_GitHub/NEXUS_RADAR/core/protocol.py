"""Protocole NXR1, lignes ASCII bornées."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Measurement:
    number: int
    angle: int
    distance_mm: int
    status: str

def parse(line):
    if len(line) > 160:
        raise ValueError("Ligne trop longue")
    fields = line.strip().split(",")
    if len(fields) >= 3 and fields[:2] == ["NXR1", "MEAS"]:
        if len(fields) != 6:
            raise ValueError("Nombre de champs incorrect")
        n, angle, distance = map(int, fields[2:5])
        status = fields[5]
        if n < 0 or not 0 <= angle <= 180 or status not in {"OK","NO_ECHO","RANGE"}:
            raise ValueError("Mesure invalide")
        if (status == "OK" and not 20 <= distance <= 4000) or (status != "OK" and distance != -1):
            raise ValueError("Distance incohérente")
        return Measurement(n, angle, distance, status)
    if len(fields) >= 3 and fields[0] == "NXR1" and fields[1] in {"READY","PONG","STATUS","ERR","ACK"}:
        return tuple(fields[1:])
    raise ValueError("Message NXR1 inconnu")

def command(name, *args):
    if name in {"PING","START","STOP","STATUS","RESET"} and not args:
        return f"NXR1,{name}\n"
    if name == "SET_ANGLE_RANGE" and len(args) == 2 and 0 <= int(args[0]) < int(args[1]) <= 180:
        return f"NXR1,{name},{int(args[0])},{int(args[1])}\n"
    if name == "SET_SPEED" and len(args) == 1 and 20 <= int(args[0]) <= 1000:
        return f"NXR1,{name},{int(args[0])}\n"
    raise ValueError("Commande invalide")
