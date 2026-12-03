#!/usr/bin/env python3
"""Rigenera assets/img/hero-letters.json (ritratto in lettere della home) da una foto.

Uso:  python3 bin/hero-letters.py assets/img/prof_pic.jpg assets/img/hero-letters.json
Richiede: pip install opencv-python-headless numpy

Il file contiene, per una griglia di W x H celle:
  lum   una cifra 0-9 per cella (luminosità della foto)
  grp   una cifra per cella (gruppo di colore, 0 = più chiaro)
  colors il colore medio di ogni gruppo
Parametri opzionali (variabili d'ambiente): K gruppi (9), AB peso del colore (3),
SIG arrotondamento delle zone (6), GW larghezza griglia (200).
"""
import json
import os
import sys

import cv2
import numpy as np

src, out = sys.argv[1], sys.argv[2]
K = int(os.environ.get("K", 9))
AB = float(os.environ.get("AB", 3))
SIG = float(os.environ.get("SIG", 6))
GW = int(os.environ.get("GW", 200))

W = 960
im = cv2.imread(src)
H = int(im.shape[0] * W / im.shape[1])
im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA)

# gruppi di colore: zone lisce ottenute con mean-shift + k-means sul colore
sm = im.copy()
for _ in range(4):
    sm = cv2.bilateralFilter(sm, 9, 45, 7)
sm = cv2.pyrMeanShiftFiltering(sm, 10, 22)
lab = cv2.cvtColor(sm, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)
lab[:, 1:] = (lab[:, 1:] - 128) * AB + 128
cv2.setRNGSeed(7)
_, lbl, cen = cv2.kmeans(lab, K, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 60, 0.3), 6, cv2.KMEANS_PP_CENTERS)
lbl = lbl.reshape(H, W)
soft = np.stack([cv2.GaussianBlur((lbl == k).astype(np.float32), (0, 0), SIG) for k in range(K)], -1)
lbl = soft.argmax(-1)
order = np.argsort(-cen[:, 0])  # dal più chiaro al più scuro
rank = np.empty(K, int)
rank[order] = np.arange(K)
colors = []
for k in order:
    b, g, r = (int(v) for v in sm[lbl == k].mean(0))
    colors.append("#%02x%02x%02x" % (r, g, b))

# luminosità con un po' di contrasto locale
gray = cv2.createCLAHE(2.0, (6, 6)).apply(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY))

GH = round(GW * H / W)
lum = cv2.resize(gray, (GW, GH), interpolation=cv2.INTER_AREA).astype(int)
grp = cv2.resize(rank[lbl].astype(np.uint8), (GW, GH), interpolation=cv2.INTER_NEAREST)
data = {
    "w": GW,
    "h": GH,
    "colors": colors,
    "lum": "".join(str(min(9, v * 10 // 256)) for v in lum.flatten()),
    "grp": "".join(str(v) for v in grp.flatten()),
}
with open(out, "w") as f:
    json.dump(data, f, separators=(",", ":"))
print(out, GW, GH, colors)
