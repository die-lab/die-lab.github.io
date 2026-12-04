#!/usr/bin/env python3
"""Genera assets/img/bologna-letters.json: la mappa dei quartieri di Bologna in lettere.

Uso:  python3 bin/bologna-letters.py quartieri.geojson assets/img/bologna-letters.json
Richiede: pip install pillow

Il geojson deve avere un poligono per quartiere con properties.name.
Il file prodotto ha lo stesso formato di hero-letters.json, così la home lo
disegna con lo stesso codice:
  lum    una cifra 0-9 per cella (9 = confine tra quartieri, 0 = fuori città)
  grp    una cifra per cella: il numero del quartiere, 9 = fuori città
  colors un colore per quartiere
  names  il nome di ogni quartiere
"""
import json
import math
import sys

from PIL import Image, ImageDraw, ImageFilter

src, out = sys.argv[1], sys.argv[2]
GW = 200  # larghezza della griglia in celle
COLORS = ["#ff7a45", "#4fc3ff", "#7fd1c7", "#ff8fa3", "#c0a3ff", "#e8c48a"]

feats = json.load(open(src))["features"]
pts = [p for f in feats for poly in f["geometry"]["coordinates"] for ring in poly for p in ring]
lon0, lon1 = min(p[0] for p in pts), max(p[0] for p in pts)
lat0, lat1 = min(p[1] for p in pts), max(p[1] for p in pts)
kx = math.cos(math.radians((lat0 + lat1) / 2))  # gradi di longitudine più corti a questa latitudine
pad = 0.06
w_deg, h_deg = (lon1 - lon0) * kx, lat1 - lat0
lon0 -= w_deg * pad / kx
lon1 += w_deg * pad / kx
lat0 -= h_deg * pad
lat1 += h_deg * pad
w_deg, h_deg = (lon1 - lon0) * kx, lat1 - lat0

S = 8  # sovracampionamento per disegnare i confini puliti
GH = round(GW * h_deg / w_deg * 11 / 14)  # le celle sono 11x14 px sullo schermo
IW, IH = GW * S, GH * S


def xy(p):
    return ((p[0] - lon0) / (lon1 - lon0) * IW, (lat1 - p[1]) / (lat1 - lat0) * IH)


grp = Image.new("L", (IW, IH), 9)
edge = Image.new("L", (IW, IH), 0)
dg, de = ImageDraw.Draw(grp), ImageDraw.Draw(edge)
for i, f in enumerate(feats):
    for poly in f["geometry"]["coordinates"]:
        dg.polygon([xy(p) for p in poly[0]], fill=i)
        for hole in poly[1:]:
            dg.polygon([xy(p) for p in hole], fill=9)
for f in feats:
    for poly in f["geometry"]["coordinates"]:
        for ring in poly:
            de.line([xy(p) for p in ring] + [xy(ring[0])], fill=255, width=S)
edge = edge.filter(ImageFilter.MaxFilter(3))

g_small = grp.resize((GW, GH), Image.NEAREST)
e_small = edge.resize((GW, GH), Image.BOX)
lum, gs = [], []
for v in range(GH):
    for u in range(GW):
        g = g_small.getpixel((u, v))
        e = e_small.getpixel((u, v))
        if e > 40:
            l = 9
        elif g == 9:
            l = 0
        else:
            l = 3
        lum.append(str(l))
        gs.append(str(g))

json.dump(
    {"w": GW, "h": GH, "colors": COLORS[: len(feats)], "names": [f["properties"]["name"] for f in feats], "lum": "".join(lum), "grp": "".join(gs)},
    open(out, "w"),
    separators=(",", ":"),
)
print(f"{out}: {GW}x{GH} celle, {len(feats)} quartieri")
