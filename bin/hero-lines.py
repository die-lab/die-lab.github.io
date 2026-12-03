#!/usr/bin/env python3
"""Rigenera assets/img/hero-lines.svg dalla foto.
Uso: AB=3 SIG=6 python3 bin/hero-lines.py assets/img/prof_pic.jpg assets/img/hero-lines.svg 9 1200
(richiede: pip install opencv-python-headless numpy)
K = numero di gruppi di colore; AB = peso del colore rispetto alla luminosità;
SIG = quanto vengono arrotondate le zone; ultimo numero = area minima di una zona."""
import cv2, numpy as np, sys, os, json
src,out,K=sys.argv[1],sys.argv[2],int(sys.argv[3])
minarea=float(sys.argv[4]) if len(sys.argv)>4 else 150
W=960
im=cv2.imread(src); H=int(im.shape[0]*W/im.shape[1])
im=cv2.resize(im,(W,H),interpolation=cv2.INTER_AREA)
sm=im.copy()
for _ in range(4): sm=cv2.bilateralFilter(sm,9,45,7)
sm=cv2.pyrMeanShiftFiltering(sm,10,22)
lab=cv2.cvtColor(sm,cv2.COLOR_BGR2LAB).reshape(-1,3).astype(np.float32)
AB=float(os.environ.get('AB','3')); lab[:,1:]=(lab[:,1:]-128)*AB+128
cv2.setRNGSeed(7)
_,lbl,cen=cv2.kmeans(lab,K,None,(cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER,60,0.3),6,cv2.KMEANS_PP_CENTERS)
lbl=lbl.reshape(H,W)
SIG=float(os.environ.get('SIG','6'))
oh=np.stack([cv2.GaussianBlur((lbl==k).astype(np.float32),(0,0),SIG) for k in range(K)],-1)
lbl=oh.argmax(-1).astype(np.uint8)
# mean original colour per cluster
groups=[]
def smooth(pts):
    n=len(pts)
    mids=[((pts[i][0]+pts[(i+1)%n][0])/2,(pts[i][1]+pts[(i+1)%n][1])/2) for i in range(n)]
    return "M%.1f %.1f"%mids[-1]+"".join("Q%d %d %.1f %.1f"%(pts[i][0],pts[i][1],mids[i][0],mids[i][1]) for i in range(n))+"Z"
P=40
order=np.argsort(-cen[:,0])  # light first
paths=[]
for gi,k in enumerate(order):
    mk=(lbl==k)
    if mk.sum()<500: continue
    b,g,r=[int(x) for x in sm[mk].mean(0)]
    col="#%02x%02x%02x"%(r,g,b)
    m=cv2.copyMakeBorder(mk.astype(np.uint8)*255,P,P,P,P,cv2.BORDER_REPLICATE)
    m=cv2.GaussianBlur(m,(0,0),1.6); m=(m>127).astype(np.uint8)*255
    cs,_=cv2.findContours(m,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)
    ds=[]
    for c in cs:
        if abs(cv2.contourArea(c))<minarea: continue
        a=cv2.approxPolyDP(c,1.4,True)[:,0,:]-P
        if len(a)<3: continue
        ds.append(smooth(a.tolist()))
    paths.append(f'<path data-g="{gi}" data-c="{col}" d="{"".join(ds)}"/>')
svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice">\n'+"\n".join(paths)+'\n</svg>'
open(out,'w').write(svg); print(out,os.path.getsize(out),len(paths))
