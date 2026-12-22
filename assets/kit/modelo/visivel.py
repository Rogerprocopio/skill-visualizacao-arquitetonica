"""Calcula o que cada ambiente enxerga, para o visualizador nao desenhar o que esta escondido atras de paredes.
Lanca raios de varios pontos de cada ambiente; vidro, cortina fina, folhagem e versos de face deixam passar, espelho reflete.
Rode depois de exportar.py quando mudar geometria e exporte de novo (exportar.py junta saida/visao.json so se a geometria for a mesma).
uso: visivel.py [pontos=120] [raios=6000]"""
import json, os, sys, time
import numpy as np
import bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector
AQ = os.path.dirname(os.path.abspath(__file__)); BR = os.path.join(AQ, "..", "web", "bruto"); NP, NR = (int(sys.argv[i]) if len(sys.argv) > i else v for i, v in ((1, 120), (2, 6000)))
C = json.load(open(f"{BR}/cena.json")); B = np.fromfile(f"{BR}/malhas.bin", np.uint8); t0 = time.time()
le = lambda o, n, t: B[o:o+n*4].view(t)
PASSA, OPACO, ESPELHO, DUPLO = 0, 1, 2, 3
P, T, QM, NF = [], [], [], []; base = 0; modo = []
for k, m in enumerate(C["malhas"]):
    t = C["materiais"].get(m["mat"], {}); modo.append(ESPELHO if m["tipo"] == "R" else PASSA if m["tipo"] in "GA" or m["anim"] or m["camada"] == "muro" or t.get("alfa") or t.get("folha") or t.get("fino") else DUPLO if t.get("duplo") else OPACO)
    if m["tipo"] in "IX": continue
    p = le(m["p"], m["nv"]*3, np.float32).reshape(-1, 3); i = le(m["i"], m["nt"]*3, np.uint32).reshape(-1, 3).astype(np.int64)
    P.append(p); T.append(i+base); QM.append(np.full(len(i), k)); base += len(p); n = np.cross(p[i[:, 1]]-p[i[:, 0]], p[i[:, 2]]-p[i[:, 0]]); NF.append(n/np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12))
P, T, QM, NF = np.concatenate(P), np.concatenate(T), np.concatenate(QM).tolist(), np.concatenate(NF).tolist()
bvh = BVHTree.FromPolygons(P.tolist(), T.tolist(), all_triangles=True); print(len(T), "triangulos", f"{time.time()-t0:.0f}s"); del P, T
ZN = sorted({m["zona"] for m in C["malhas"]}); zi = {z: i for i, z in enumerate(ZN)}; mz = [zi[m["zona"]] for m in C["malhas"]]; gr = [m["mat"] == "grama" for m in C["malhas"]]; ext = {zi[z] for z in ZN if z.startswith("ext")}
R = np.random.default_rng(4); OB = np.array(C["obstaculos"], dtype=object); OB = np.array([o[:6] for o in OB], float)
def livre(x, y, z): return not ((x > OB[:, 0]-.12) & (x < OB[:, 3]+.12) & (y > OB[:, 1]-.12) & (y < OB[:, 4]+.12) & (OB[:, 2] < z+.1) & (OB[:, 5] > z-.5)).any()
V = {}
for a in C["ambientes"]:
    if a.get("externo") or not a["rects"]: continue
    vis = {zi[a["id"]]} if a["id"] in zi else set(); arv = gra = False; pts = []; tent = 0
    while len(pts) < NP and tent < 4000:
        tent += 1; q = a["rects"][R.integers(len(a["rects"]))]; x, y = R.uniform(q[0]-.22, q[2]+.22), R.uniform(q[1]-.22, q[3]+.22); z = a["z"]+R.uniform(1.35, 1.68)
        if livre(x, y, z): pts.append((x, y, z))
    if a.get("vista"): pts.append(tuple(a["vista"][:3]))
    for x, y, z in pts:
        D = R.normal(size=(NR, 3)); D /= np.linalg.norm(D, axis=1, keepdims=True)
        for d in D:
            o = Vector((x, z, -y)); d = Vector(d)
            for _ in range(24):
                loc, _n, f, _d = bvh.ray_cast(o, d)
                if f is None: arv = True; break
                k = QM[f]; vis.add(mz[k]); gra |= gr[k]; n = NF[f]; fr = d[0]*n[0]+d[1]*n[1]+d[2]*n[2]; q = modo[k]
                if mz[k] in ext: arv = True
                if q == ESPELHO and fr < 0: d = d-2*fr*Vector(n)
                elif q == DUPLO or (q == OPACO and fr < 0): break
                o = loc+d*2e-3
    V[a["id"]] = dict(z=sorted(ZN[i] for i in vis), arvores=arv, grama=gra); nt = sum(m["nt"] for k, m in enumerate(C["malhas"]) if mz[k] in vis and m["tipo"] not in "IX")
    print(f"{a['id']:10s} {len(pts):3d} pts  {nt//1000:5d} mil tri  {'arvores' if arv else '':8s}{'grama' if gra else '':6s} nao ve: {' '.join(z for z in ZN if zi[z] not in vis)}", flush=True)
json.dump(dict(chave=[len(C["malhas"]), sum(m["nv"] for m in C["malhas"]), sum(m["nt"] for m in C["malhas"])], zonas=ZN, ve=V), open(os.path.join(AQ, "saida", "visao.json"), "w")); print(f"{time.time()-t0:.0f}s")
