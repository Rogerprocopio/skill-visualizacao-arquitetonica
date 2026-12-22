"""Desenha janelas do projeto em imagem, para ver o que as linhas dizem. Coordenadas em metros, como no inventario.
uso: python ferramentas/plota.py [--dxf arq] saida.png x0,y0,x1,y1 [largura_px] [--layers A,B] [--sem C,D]   (repita saida e janela para varias de uma vez)
As imagens vao para dados/img (nunca publicadas). Janela de 12 x 12 m em 2400 px deixa cotas legiveis."""
import os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cad, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
ar = sys.argv[1:]; op = lambda n: (lambda i: (ar.pop(i), ar.pop(i))[1])(ar.index(n)) if n in ar else None; dxf, so, sem = op("--dxf"), op("--layers"), op("--sem"); D = cad.desenho(dxf); k = cad.escala(D)[0]; so, sem = (set(x.split(",")) if x else set() for x in (so, sem)); os.makedirs(cad.IMG, exist_ok=True)
S = [(q[0]/k, q[1]) for q in D["segs"] if (not so or q[1] in so) and q[1] not in sem]; lays = sorted({q[1] for q in D["segs"]}); cm = plt.get_cmap("tab20"); cor = {l: tuple(np.array(cm(i % 20))*[.8, .8, .8, 1]) for i, l in enumerate(lays)}
while len(ar) >= 2:
    out, j = ar.pop(0), [float(v) for v in ar.pop(0).split(",")]; W = int(ar.pop(0)) if ar and ar[0].isdigit() else 2000; x0, y0, x1, y1 = j; w, h = x1-x0, y1-y0; H = int(W*h/w); fig = plt.figure(figsize=(W/100, H/100), dpi=100); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.axis("off")
    q = [s for s in S if s[0][:, 0].max() >= x0 and s[0][:, 0].min() <= x1 and s[0][:, 1].max() >= y0 and s[0][:, 1].min() <= y1]; ax.add_collection(LineCollection([s[0] for s in q], colors=[cor[s[1]] for s in q], linewidths=.9))
    for x, y, hh, r, s, l, _ in D["textos"]:
        x, y, hh = x/k, y/k, hh/k
        if x0 <= x <= x1 and y0 <= y <= y1 and (not so or l in so) and l not in sem and hh/w*W*.72 > 3: ax.text(x, y, s[:70].replace("$", "S"), fontsize=min(hh/w*W*.72, 40), rotation=r, color="#b00000", clip_on=True)
    out = out if os.path.dirname(out) else os.path.join(cad.IMG, out); fig.savefig(out); plt.close(fig); print(out, f"{W}x{H}", len(q), "linhas")
