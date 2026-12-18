"""Produit des icônes PNG et ICO sans dépendance supplémentaire."""
import math
import struct
import zlib
from pathlib import Path

root=Path(__file__).resolve().parents[1]/"assets"
root.mkdir(exist_ok=True)
n=128
rows=[]
for y in range(n):
    row=bytearray([0])
    for x in range(n):
        dx,dy=x-64,102-y
        r=math.hypot(dx,dy)
        arc=dy>=0 and any(abs(r-v)<1.6 for v in (22,38,52))
        line=abs(dx-0.51*dy)<2 and 0<=dy<=53
        base=abs(y-102)<2 and 12<=x<=116
        row.extend((0,255,117,255) if arc or line or base or r<5 else (8,11,10,255))
    rows.append(row)
def chunk(tag,data):
    return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data)&0xffffffff)
png=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",n,n,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(b"".join(rows)))+chunk(b"IEND",b"")
(root/"nexus.png").write_bytes(png)
(root/"nexus.ico").write_bytes(struct.pack("<HHH",0,1,1)+struct.pack("<BBBBHHII",n,n,0,0,1,32,len(png),22)+png)
