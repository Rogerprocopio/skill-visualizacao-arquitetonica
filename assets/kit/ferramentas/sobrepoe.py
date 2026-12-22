"""Prova de fidelidade: poe projeto/casa.json em cima do desenho original e mede se cada parede e cada vao caem sobre as linhas dele.
uso: python ferramentas/sobrepoe.py [terreo=x,y superior=x,y] [--dxf arquivo] [--tol 0.02]
Origem de cada pavimento, em metros do desenho: nos argumentos ou em casa.json > "notas": {"origem": {"terreo": [x, y]}}.
Saida: dados/img/sobrepoe_<pav>.png (cinza: desenho; verde: confere; vermelho: nao achou linha correspondente) e a lista do que nao coincide."""
import os, re, sys
import numpy as np
import shapely
from shapely.geometry import LineString, Point
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "modelo"))
import cad, casa as C
ar = sys.argv[1:]; op = lambda n, d=None: ar[ar.index(n)+1] if n in ar else d; OR = {k: v for k, v in C.CASA.get("notas", {}).get("origem", {}).items()} if isinstance(C.CASA.get("notas"), dict) else {}
OR.update({a.split("=")[0]: [float(t) for t in a.split("=")[1].split(",")] for a in ar if re.fullmatch(r"\w+=-?[\d.]+,-?[\d.]+", a)}); TOL = float(op("--tol", .02))
if not OR: sys.exit(__doc__)
D = cad.desenho(op("--dxf")); k = cad.escala(D)[0]; import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
ruim = 0; tot = [0, 0]; sem = []
for p in C.PAV:
    if p.id not in OR: print(f"{p.id}: sem origem informada; nao conferido"); continue
    o = np.array(OR[p.id], float); x0, y0, x1, y1 = p.cheio.buffer(1.5).bounds; S = []; Q = []
    for q, l, t, *_ in D["segs"]:
        q = q/k-o
        if q[:, 0].max() < x0 or q[:, 0].min() > x1 or q[:, 1].max() < y0 or q[:, 1].min() > y1: continue
        Q.append(q)
        if t != "DIMENSION": S += [(a, b) for a, b in zip(q[:-1], q[1:]) if np.linalg.norm(b-a) > .02]
    if not S: print(f"{p.id}: nenhuma linha do desenho nessa origem"); ruim += 1; continue
    A = np.array([a for a, _ in S]); B = np.array([b for _, b in S]); U = (B-A)/np.linalg.norm(B-A, axis=1)[:, None]; T = shapely.STRtree(shapely.linestrings(np.stack([A, B], 1))); PT = shapely.STRtree(shapely.points(np.concatenate([A, B]))); pv = shapely.union_all([v.planta.buffer(.03) for v in p.vaos]) if p.vaos else Point(1e6, 0); des = []
    def na_linha(P, u):                          # quanto da face cai sobre linhas paralelas do desenho
        i, j = T.query(shapely.points(P), predicate="dwithin", distance=TOL); m = np.abs(U[j] @ u) > .998; return np.isin(np.arange(len(P)), i[m])
    for n, w in enumerate(q for q in C.CASA["paredes"] if q["pav"] == p.id):
        if "eixo" not in w: des.append((C.forma(w), None, "")); continue
        a, b = np.array(w["eixo"][:2], float), np.array(w["eixo"][2:], float); L = np.linalg.norm(b-a); u = (b-a)/L; nn = np.array([-u[1], u[0]]); e = w.get("esp", .15)/2; s = np.arange(.12, L-.12, .05); r = []
        for sg in (1, -1):
            P = a+u*s[:, None]+nn*sg*e if len(s) else np.zeros((0, 2)); m = np.array([not pv.contains(Point(q)) and p.alv.buffer(-.02).distance(Point(q+nn*sg*.06)) > .03 for q in P], bool) if len(P) else np.zeros(0, bool); P = P[m]; r.append(na_linha(P, u).mean() if len(P) > 2 else None)
        v = [x for x in r if x is not None]; ok = bool(min(v) >= .7) if v else None; tot[0] += ok is not None; ruim += ok is False; sem += [f"{p.id} {w['eixo']}"] if ok is None else []; des.append((C.forma(w), ok, ""))
        if ok is False:                          # diz para onde a parede deveria ir
            Zs = []
            for d in np.arange(-.40, .401, .01):
                z = []
                for sg in (1, -1): P = a+u*s[:, None]+nn*(sg*e+d); z.append(na_linha(P, u).mean() if len(P) else 0)
                Zs.append((min(z), d))
            t_ = max(z for z, _ in Zs); melhor = (t_, float(np.mean([d for z, d in Zs if z > t_-.02])))
            print(f"  {p.id}: parede {w['eixo']} esp {w.get('esp', .15)}: so {min(v)*100:.0f}% de uma face cai sobre linhas do desenho"+(f"; deslocada {melhor[1]*100:+.0f} cm em ({nn[0]:+.0f}, {nn[1]:+.0f}) ela coincide" if melhor and melhor[0] > .7 else "; confira espessura e posicao"))
    vs = []
    for v in p.vaos:                             # cada batente precisa de uma ponta ou linha atravessada no desenho
        falta = []
        for sg, lado in ((-1, "inicio"), (1, "fim")):
            c = v.c+v.u*sg*v.larg/2; q = [c+v.n*h*v.esp/2 for h in (-1, 1)]; ponta = any(len(PT.query(Point(x), predicate="dwithin", distance=TOL+.015)) for x in q); i = T.query(Point(c), predicate="dwithin", distance=TOL+.01); atr = any(abs(U[j] @ v.n) > .99 for j in i)
            if not (ponta or atr): falta.append(lado)
        tot[1] += 1; ruim += bool(falta); vs.append((v, not falta))
        if falta: print(f"  {p.id}: vao {v.id} ({v.larg:.2f} m em {v.c.round(2).tolist()}): {' e '.join(falta)} nao coincide com o desenho")
    f = plt.figure(figsize=((x1-x0)*1.3, (y1-y0)*1.3), dpi=100); ax = f.add_axes([0, 0, 1, 1]); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.axis("off"); ax.add_collection(LineCollection(Q, colors="#777777", linewidths=.7)); cor = {True: "#1f9d45", False: "#e02020", None: "#d8a000"}
    for g, ok, _ in des:
        for q in C.polys(g): ax.fill(*q.exterior.xy, color=cor[ok], alpha=.38, lw=0)
    for v, ok in vs: q = v.planta.exterior.xy; ax.fill(*q, color="white", alpha=.75, lw=0); ax.plot(*q, color=cor[ok], lw=1.2); ax.text(*(v.c+v.n*.12), f"{v.id} {v.tipo} {v.larg:.2f}x{v.alt:.2f}", fontsize=7.5, color=cor[ok], ha="center")
    for a in p.ambs: c = a.poly.representative_point(); ax.text(c.x, c.y, f"{a.nome}\n{a.area:.2f} m2 | projeto {a.q.get('area_projeto', '?')}".replace("$", "S"), fontsize=8, ha="center", color="#1040a0")
    if not p.vazio.is_empty: [ax.plot(*q.exterior.xy, "--", color="#8020c0", lw=1.4) for q in C.polys(p.vazio)]
    os.makedirs(cad.IMG, exist_ok=True); f.savefig(os.path.join(cad.IMG, f"sobrepoe_{p.id}.png")); plt.close(f); print(f"{p.id}: dados/img/sobrepoe_{p.id}.png")
if sem: print("  curtas demais ou tomadas por vaos, olhe na imagem (amarelo):", "; ".join(sem))
print(f"{tot[0]} paredes e {tot[1]} vaos conferidos; {ruim} nao coincidem"+("" if ruim else ": o modelo esta em cima do desenho")); sys.exit(1 if ruim else 0)
