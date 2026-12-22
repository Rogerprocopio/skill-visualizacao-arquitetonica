"""Primeira versao de casa.json a partir das linhas da planta: paredes com espessura, vaos, ambientes e areas. E um rascunho para revisar sobre o desenho, nao a verdade.
uso: python ferramentas/esboca.py terreo=x0,y0,x1,y1 [superior=x0,y0,x1,y1] [--origem terreo=x,y] [--paredes LAYER1,LAYER2] [--janelas LAYER] [--esp .15,.10] [--saida projeto/casa.rascunho.json]
Janelas em metros (inventario.py). Origem: canto frontal esquerdo do lote ou da casa; o mesmo ponto fisico em todos os pavimentos. Sem --origem, usa o canto da maior figura fechada.
Sem --paredes, escolhe os layers com mais linhas duplas; sem --esp, as espessuras mais frequentes. Em desenho com tudo no mesmo layer, informe as espessuras cotadas.
Grava tambem dados/img/esboco_<pav>.png: desenho em cinza, paredes em vermelho, vaos em azul, ambientes em verde, duvidas em laranja."""
import collections, json, math, os, re, sys
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cad
from inventario_re import AMB, AREA
ar = sys.argv[1:]; op = lambda n, d=None: ar[ar.index(n)+1] if n in ar else d; ABERTO = {}; OPS = ("--esp", "--paredes", "--janelas", "--saida", "--dxf"); XY = [(a.split("=")[0], [float(v) for v in a.split("=")[1].split(",")]) for a in ar if re.fullmatch(r"\w+=-?[\d.]+(,-?[\d.]+)+", a)]; J = {k: v for k, v in XY if len(v) == 4}; OR = {k: v for k, v in XY if len(v) == 2}      # 4 numeros = janela; 2 = origem
if not J: sys.exit(__doc__)
D = cad.desenho(op("--dxf")); K = cad.escala(D)[0]; LAY = {q[1] for q in D["segs"]}
LP = set(op("--paredes", "").split(","))-{""}; LJ = set(op("--janelas", "").split(","))-{""} or {l for l in LAY if re.search(r"JANEL|ESQUAD|WIND|GLAZ|VIDRO|CAIXIL|PORTA|DOOR", l, re.I)}
EMIN, EMAX = .055, .42; DIM = re.compile(r"(\d+[.,]?\d*)\s*[xX×]\s*(\d+[.,]?\d*)(?:\s*[/xXhH=Pp. ]+\s*(\d+[.,]\d+))?"); num = lambda s: float(s.replace(",", ".")); r2 = lambda v: round(float(v), 3)

def une(I, tol=.004):
    out = []
    for a, b in sorted(I):
        if out and a <= out[-1][1]+tol: out[-1][1] = max(out[-1][1], b)
        else: out.append([a, b])
    return out
def direcoes(Q):
    """segmentos agrupados por direcao: {angulo: [(afastamento, inicio, fim)]}"""
    G = collections.defaultdict(list)
    for q in Q:
        for a, b in zip(q[:-1], q[1:]):
            L = np.linalg.norm(b-a)
            if L < .03: continue
            t_ = math.degrees(math.atan2(*(b-a)[::-1])) % 180; t_ = round(t_*2)/2 % 180; u = np.array([math.cos(math.radians(t_)), math.sin(math.radians(t_))]); n = np.array([-u[1], u[0]]); G[t_].append((float((a+b)/2 @ n), *sorted((float(a @ u), float(b @ u)))))
    return G
def faixas(G):
    """faixas de alvenaria: pares de linhas paralelas vizinhas"""
    F = []
    for t_, L in G.items():
        u = np.array([math.cos(math.radians(t_)), math.sin(math.radians(t_))]); n = np.array([-u[1], u[0]]); R = []
        for d, a, b in sorted(L):
            r = next((r for r in R if abs(r[0]-d) < .006), None)
            if r: r[1].append((a, b))
            else: R.append([d, [(a, b)]])
        R = [(d, une(I)) for d, I in R]
        for i, (d0, A) in enumerate(R):
            resto = A                          # so casa com a linha mais proxima em cada trecho
            for d1, B in R[i+1:]:
                e = d1-d0
                if e > EMAX: break
                if e < EMIN: continue
                com = [[max(a, c), min(b, f)] for a, b in resto for c, f in B if min(b, f)-max(a, c) > .045]
                for a, b in com: F.append(dict(t=t_, u=u, n=n, d=(d0+d1)/2, e=e, a=a, b=b))
                novo = []
                for a, b in resto:
                    p = a
                    for c, f in sorted(com):
                        if c >= b or f <= a: continue
                        if c-p > .045: novo.append([p, c])
                        p = max(p, f)
                    if b-p > .045: novo.append([p, b])
                resto = novo
    return F
def acha_layers():
    """layers em que ha mais metros de linhas duplas com espessura de parede, dentro das janelas pedidas"""
    P = {}
    for x0, y0, x1, y1 in J.values():
        por = collections.defaultdict(list)
        for q, l, t, *_ in D["segs"]:
            if t in ("DIMENSION", "INSERT") or len(q) > 40: continue
            q = q/K
            if ((q[:, 0] > x0) & (q[:, 0] < x1) & (q[:, 1] > y0) & (q[:, 1] < y1)).all(): por[l].append(q-[x0, y0])
        for l, Q in por.items(): f = [f for f in faixas(direcoes(Q)) if .09 <= f["e"] <= .26 and f["b"]-f["a"] > .3]; P[l] = P.get(l, 0)+sum(f["b"]-f["a"] for f in f)
    return sorted(((round(v, 1), l) for l, v in P.items() if v > 5), reverse=True)
def planta(pav, W):
    x0, y0, x1, y1 = W; ins = lambda q: ((q[:, 0] > x0) & (q[:, 0] < x1) & (q[:, 1] > y0) & (q[:, 1] < y1)).all(); S = [(q[0]/K, q[1], q[2]) for q in D["segs"]]; S = [q for q in S if ins(q[0])]; o = OR.get(pav)
    if o is None:
        fe = [q[0] for q in S if len(q[0]) > 3 and np.allclose(q[0][0], q[0][-1])]; b = max(fe, key=lambda q: np.ptp(q[:, 0])*np.ptp(q[:, 1])) if fe else np.concatenate([q[0] for q in S if q[1] in LP]); o = b.min(0); print(f"{pav}: origem adotada {o[0]:.3f},{o[1]:.3f} (confira; use --origem para trocar)")
    o = np.array(o, float); OR[pav] = [round(float(t), 4) for t in o]; S = [(q-o, l, t) for q, l, t in S]; G = direcoes([q for q, l, t in S if l in LP and t != "DIMENSION" and not (l in SOLTAS and t == "INSERT")])
    F = faixas(G); hi = collections.Counter()
    for f in F:
        if f["b"]-f["a"] > .5: hi[round(f["e"], 2)] += f["b"]-f["a"]
    top = max([v for e, v in hi.items() if .08 <= e <= .30] or [0]); ES = [float(x) for x in op("--esp", "").split(",") if x] or [e for e, v in hi.items() if .08 <= e <= .30 and v > .22*top]; F = [f for f in F if any(abs(f["e"]-e) < .012 for e in ES)]; pav in ABERTO or print(f"{pav}: espessuras de parede {', '.join(f'{e:.2f} ({hi[e]:.0f} m)' for e in sorted(ES))}"+(f"; ignoradas {', '.join(f'{e:.2f} ({v:.0f} m)' for e, v in hi.most_common(6) if e not in ES)}" if not op("--esp") else ""))
    F = [f for f in F if f["b"]-f["a"] > .8*f["e"] or f["b"]-f["a"] > .3]; pol = lambda f, a=None, b=None: Polygon([f["u"]*s+f["n"]*(f["d"]+h) for s, h in ((f["a"] if a is None else a, -f["e"]/2), (f["b"] if b is None else b, -f["e"]/2), (f["b"] if b is None else b, f["e"]/2), (f["a"] if a is None else a, f["e"]/2))])
    # um quadrado de canto casa nas duas direcoes; fica com a faixa mais longa
    ripa = lambda f: sum(1 for g in F if g["t"] == f["t"] and .02 < abs(g["d"]-f["d"]) < .9 and min(f["b"], g["b"])-max(f["a"], g["a"]) > .5*(f["b"]-f["a"])) >= 4; F = [f for f in F if not ripa(f)]      # cinco faixas paralelas em menos de 1 m: deck, espreguicadeira, piso, degrau
    pv = [pol(f).buffer(.03) for f in F]; tr = shapely.STRtree(pv) if pv else None
    while F:                                   # ilhas curtas (moveis, simbolos) saem: parede encosta em parede
        alin = lambda f: any(g is not f and g["t"] == f["t"] and abs(g["d"]-f["d"]) < .02 and abs(g["e"]-f["e"]) < .012 and max(f["a"], g["a"])-min(f["b"], g["b"]) < 4 and g["b"]-g["a"] > 1 for g in F)      # trecho entre duas janelas
        viz = [sum(1 for j in tr.query(p, predicate="intersects") if j != i) or (F[i]["b"]-F[i]["a"] > .3 and alin(F[i])) for i, p in enumerate(pv)]; k = [i for i, f in enumerate(F) if viz[i] or f["b"]-f["a"] > 2.5]
        if len(k) == len(F): break
        F = [F[i] for i in k]; pv = [pv[i] for i in k]; tr = shapely.STRtree(pv) if pv else None
    F.sort(key=lambda f: -(f["b"]-f["a"])); solido = Polygon(); ficam = []
    for f in F:
        p = pol(f)
        if p.difference(solido).area > .25*p.area: ficam.append(f); solido = solido.union(p.buffer(1e-4, join_style=2))
    solido = unary_union([pol(f) for f in ficam]).buffer(.11, join_style=2).buffer(-.109, join_style=2)      # fecha os encontros em T e os cantos
    AR = [(np.array(a[:2])/K-o, a[2]/K, a[3], a[4], a[5]) for a in D["arcos"] if x0 < a[0]/K < x1 and y0 < a[1]/K < y1 and .5 < a[2]/K < 1.5 and 70 < (a[4]-a[3]) % 360 < 110]; TX = [(np.array(t[:2])/K-o, t[2]/K, t[4]) for t in D["textos"] if x0 < t[0]/K < x1 and y0 < t[1]/K < y1 and t[4]]; JL = [q for q, l, t in S if l in LJ and l not in LP]
    eixos = collections.defaultdict(list)
    for f in ficam: eixos[next((k for k in eixos if k[0] == f["t"] and abs(k[1]-f["d"]) < .03 and abs(k[2]-f["e"]) < .03), (f["t"], f["d"], f["e"]))].append(f)
    PA, VA, CA = [], [], []; usados = set(); caps = [(a, b) for q, l, t in S if l in LP and t != "DIMENSION" for a, b in zip(q[:-1], q[1:])]
    for (t_, d, e), L in eixos.items():           # intervalos sem alvenaria ao longo de cada eixo
        u, n = L[0]["u"], L[0]["n"]; I = une([(f["a"], f["b"]) for f in L], .02); lin = LineString([u*(I[0][0]-5)+n*d, u*(I[-1][1]+5)+n*d]); so = une(sorted([tuple(sorted((np.array(g.coords[0]) @ u, np.array(g.coords[-1]) @ u))) for g in shapely.get_parts(solido.intersection(lin)) if g.length > .02]), .01)
        bat = sorted(float(a @ u) for a, b in caps if abs((a-b) @ u) < .006 and min(a @ n, b @ n) < d-e*.3 and max(a @ n, b @ n) > d+e*.3)      # batentes: linhas que atravessam a espessura
        for (a1, _x), (b0, _y) in zip([(i[1], 0) for i in so[:-1]], [(i[0], 0) for i in so[1:]]):
            if b0-a1 < .35 or b0-a1 > 7 or not any(abs(i[1]-a1) < .16 or abs(i[0]-b0) < .16 for i in I): continue
            g0 = max([w for w in bat if a1-.01 <= w <= a1+.32] or [a1]); g1 = min([w for w in bat if b0-.32 <= w <= b0+.01] or [b0]); v = g1-g0
            if v >= .35: CA.append(dict(k=(t_, d, e), u=u, n=n, d=d, e=e, a1=a1, b0=b0, g0=g0, g1=g1, v=v, c=u*(g0+g1)/2+n*d, meu=any(abs(i[1]-a1) < .16 for i in I) and any(abs(i[0]-b0) < .16 for i in I), arc=[]))
    pares = sorted((abs(A[1]-g["v"]/q)+.5*di, i, j, q) for i, A in enumerate(AR) for j, g in enumerate(CA) for q in ((1, 2) if g["v"] > 1.15 else (1,)) for di in [min(float(np.linalg.norm(A[0]-(g["u"]*s+g["n"]*g["d"]))) for s in (g["g0"], g["g1"]))] if abs(A[1]-g["v"]/q) < .12 and di < g["e"]/2+.14)
    for _, i, j, q in pares:                      # cada arco de porta fica com o vao que melhor lhe serve
        if i in usados or len(CA[j]["arc"]) >= q: continue
        usados.add(i); CA[j]["arc"].append(i)
    cheios = collections.defaultdict(list)
    for g in CA:
        u, n, d, e, v, c = (g[k] for k in ("u", "n", "d", "e", "v", "c")); jn = 0
        for q in JL:
            for a, b in zip(q[:-1], q[1:]):
                if abs((b-a) @ n) < .01 and abs(a @ n-d) < e/2+.06: jn += max(0, min(max(a @ u, b @ u), g["g1"])-max(min(a @ u, b @ u), g["g0"]))
        tp = "porta" if g["arc"] else "janela" if jn > .8*v else None
        if tp is None and (not (v < 4.5 and g["meu"]) or any(np.linalg.norm(c-x) < .05 for x in ABERTO.get(pav, []))): continue
        q = dict(id=None, pav=pav, tipo=tp or "vao", em=[r2(c[0]), r2(c[1])], larg=round(float(v), 2), _n=n); dv = []
        for _, s in sorted([(float(np.linalg.norm(p-c)), s) for p, h, s in TX if DIM.search(s) and np.linalg.norm(p-c) < max(1.1, v/2+.5)]):
            w = [num(x) if x else None for x in DIM.search(s).groups()]; w = [x/100 if x and x > 12 else x for x in w]
            if w[0] and .35 < w[0] < 8 and w[1] and abs(w[0]-v) < .35:
                q["alt"] = w[1]
                if w[2] is not None and tp == "janela": q["peitoril"] = w[2]
                if abs(w[0]-v) > .03: dv.append(f"texto diz {w[0]:.2f}, desenho mede {v:.2f}")
                break
        if tp == "janela" and q.get("alt", 0) >= 1.9 and not q.get("peitoril"): q["tipo"] = tp = "correr"; q.pop("peitoril", None)
        if "alt" not in q: q["alt"] = 2.1 if tp != "janela" else 1.1; dv.append("altura presumida")
        if tp == "janela" and "peitoril" not in q: q["peitoril"] = 1.0; dv.append("peitoril presumido")
        if tp is None: dv.append("passagem sem porta nem janela no desenho: confirme")
        if len(g["arc"]) == 2: dv.append("porta de duas folhas")
        VA.append((q, dv)); cheios[g["k"]].append([g["a1"], g["b0"]])
    eq = []
    for k, L in eixos.items():
        u, n, d, e = L[0]["u"], L[0]["n"], k[1], k[2]
        for a, b in une([[f["a"], f["b"]] for f in L]+cheios[k], .24): eq.append(dict(u=u, n=n, d=d, e=e, a=a, b=b, t=k[0]))
    for w in eq:                                  # pontas: ate a face de fora do canto; em canto inclinado, ate o encontro dos eixos
        for lado, sg in (("a", -1), ("b", 1)):
            s = w[lado]; p = w["u"]*s+w["n"]*w["d"]; g = LineString([p-w["u"]*sg*.01, w["u"]*(s+sg*EMAX)+w["n"]*w["d"]]).intersection(solido); k = max([abs(np.array(q) @ w["u"]-s) for h in shapely.get_parts(g) if h.length and h.distance(Point(p)) < .02 for q in h.coords] or [0]); novo = s+sg*(k if .02 < k < EMAX-.01 else 0)
            for z in eq:
                an = min(abs(z["t"]-w["t"]), 180-abs(z["t"]-w["t"]))
                if z is w or an == 0 or an == 90 and .02 < k < EMAX-.01: continue
                M = np.array([w["n"], z["n"]]); x = np.linalg.solve(M, [w["d"], z["d"]]); sw, sz = float(x @ w["u"]), float(x @ z["u"])
                if an == 90:                      # canto reto desenhado com as paredes separadas
                    if abs(sw-s) < z["e"]/2+.04 and min(abs(sz-z["a"]), abs(sz-z["b"])) < w["e"]/2+.04: novo = sw+sg*z["e"]/2
                elif abs(sw-s) < .4 and min(abs(sz-z["a"]), abs(sz-z["b"])) < .4: novo = sw+sg*w["e"]/2
            w["n"+lado] = novo
    for w in eq: p, q = (w["u"]*w[k]+w["n"]*w["d"] for k in ("na", "nb")); PA.append(dict(pav=pav, eixo=[r2(p[0]), r2(p[1]), r2(q[0]), r2(q[1])], esp=round(w["e"], 3), cantos=False))
    for i, A in enumerate(AR):
        if i not in usados: pav in ABERTO or DU.append(f"{pav}: ha um arco de porta (folha de {A[1]:.2f} m) com a dobradica em ({A[0][0]:.2f}, {A[0][1]:.2f}) sem vao reconhecido; inclua a porta")
    alv = unary_union([LineString([p["eixo"][:2], p["eixo"][2:]]).buffer(p["esp"]/2, cap_style=2) for p in PA]).buffer(.004, join_style=2); cel = [c for g in shapely.get_parts(alv) if isinstance(g, Polygon) for r in g.interiors for c in shapely.get_parts(Polygon(r).difference(alv)) if c.area > .6]; AB, us = [], {}
    for p, h, s in sorted(TX, key=lambda t: -t[1]):
        if not AMB.search(s) or len(s) > 60: continue
        a = sorted([(float(np.linalg.norm(p-w)), num(AREA.search(z).group(1))) for w, _, z in TX if AREA.search(z)]); i = re.sub(r"\W+", "_", s.lower().translate(str.maketrans("áàâãéêíóôõúç", "aaaaeeiooouc"))).strip("_")[:24]; k = i; j = 2
        while k in us: k = f"{i}{j}"; j += 1
        us[k] = 1; c = next((c for c in cel if c.contains(Point(p))), None); nm = s[0]+s[1:].lower() if s.isupper() else s; q = dict(id=k, nome=nm, pav=pav, ponto=[r2(p[0]), r2(p[1])]); dv = []
        if a and a[0][0] < 1.6: q["area_projeto"] = a[0][1]
        if re.search(r"BANH|BWC|\bWC|LAVABO|LAVAND|SERVI", s, re.I): q["molhado"] = True
        if c is None: dv.append("ponto fora de espaco fechado: use poligono, ou marque externo")
        elif any(c.contains(Point(z["ponto"])) for z, *_ in AB): dv.append("no mesmo espaco fechado que "+next(z["id"] for z, *_ in AB if c.contains(Point(z["ponto"])))+": separe com uma divisa")
        else:
            q["_area"] = round(c.area, 2)
            if q.get("area_projeto") and abs(c.area-q["area_projeto"]) > max(.1, .01*q["area_projeto"]): dv.append(f"espaco fechado mede {c.area:.2f}, texto diz {q['area_projeto']:.2f}: falta parede ou divisa, ou o texto inclui outra area")
        AB.append((q, dv, c))
    vaz = [c for c in cel if not any(c.contains(Point(q["ponto"])) for q, *_ in AB)]
    for i, (q, _) in enumerate(sorted(VA, key=lambda t: (t[0]["tipo"] not in ("porta", "vao"), t[0]["em"][1], t[0]["em"][0]))): q["id"] = f"{'P' if q['tipo'] in ('porta', 'correr') else 'V' if q['tipo'] == 'vao' else 'J'}{pav[0].upper()}{i+1:02d}"
    if pav not in ABERTO:                         # passagem que da num espaco sem nome (boca de corredor): ali nao ha parede, os dois lados sao o mesmo ambiente
        lado = lambda q, sg: next((c for c in cel if c.contains(Point(np.array(q["em"])+sg*q["_n"]*.35))), None); com = lambda c: c is None or any(c.contains(Point(z["ponto"])) for z, *_ in AB); ABERTO[pav] = [np.array(q["em"]) for q, _ in VA if q["tipo"] == "vao" and com(lado(q, 1)) != com(lado(q, -1))]
        if ABERTO[pav]: DU.extend(f"{pav}: trecho aberto na parede perto de ({x[0]:.2f}, {x[1]:.2f}), sem porta desenhada; ficou sem parede. Se houver verga, una as paredes e inclua um vao" for x in ABERTO[pav]); return planta(pav, W)
    [q.pop("_n", None) for q, _ in VA]; desenha(pav, S, PA, VA, AB, vaz, alv); return PA, VA, AB, vaz
def desenha(pav, S, PA, VA, AB, vaz, alv):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection
    x0, y0, x1, y1 = alv.buffer(1.5).bounds; f = plt.figure(figsize=((x1-x0)*1.25, (y1-y0)*1.25), dpi=100); ax = f.add_axes([0, 0, 1, 1]); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.axis("off"); ax.add_collection(LineCollection([q[0] for q in S], colors="#8a8a8a", linewidths=.7)); esc = lambda t: t.replace("$", "S")
    for p in PA: a = np.array(p["eixo"]).reshape(2, 2); g = LineString(a).buffer(p["esp"]/2, cap_style=2); ax.fill(*g.exterior.xy, color="#d8302a", alpha=.35, lw=0)
    for q, dv in VA: ax.plot(*q["em"], "s", color="#ff8c00" if dv else "#1660c8", ms=7); ax.text(q["em"][0]+.08, q["em"][1]+.08, f"{q['id']} {q['tipo']} {q['larg']:.2f}x{q['alt']:.2f}", fontsize=8, color="#c06000" if dv else "#1660c8")
    for q, dv, c in AB:
        if c is not None: ax.fill(*c.exterior.xy, color="#ff8c00" if dv else "#2aa84a", alpha=.13, lw=0)
        ax.text(*q["ponto"], esc(f"{q['nome']}\nmodelo {q.get('_area', '?')} | projeto {q.get('area_projeto', '?')}"), fontsize=8, ha="center", color="#c06000" if dv else "#157a30")
    for c in vaz: ax.fill(*c.exterior.xy, color="#ff8c00", alpha=.25, lw=0); r = c.representative_point(); ax.text(r.x, r.y, f"sem nome\n{c.area:.2f} m2", fontsize=8, ha="center", color="#c06000")
    os.makedirs(cad.IMG, exist_ok=True); f.savefig(os.path.join(cad.IMG, f"esboco_{pav}.png")); plt.close(f)
if not LP:
    N = acha_layers(); nome = {l for v, l in N if re.search(r"PARED|ALVEN|WALL|\bPAR\b", l, re.I) and v > .35*N[0][0]}; LP = nome or {l for v, l in N[:1]}; print("metros de linha dupla por layer:", ", ".join(f"{l} {v:.0f}" for v, l in N[:6]))
if not LP: sys.exit("nao achei linhas duplas com espessura de parede; informe --paredes. Layers: "+", ".join(sorted(LAY)))
SOLTAS = {l for l in LP if sum(q[1] == l and q[2] not in ("INSERT", "DIMENSION") for q in D["segs"]) > 20}      # quando o layer tem linhas soltas, os blocos dele sao moveis e simbolos
if not op("--janelas") and not any(l in LJ for l in {q[1] for q in D["segs"]}): LJ = {q[1] for q in D["segs"]}-LP
print("paredes em", sorted(LP), "| esquadrias em", sorted(LJ)[:8], f"| 1 m = {K} unidade(s)")
C = dict(nome="", tipo="casa", norte=90, lote=[], pavimentos=[], paredes=[], divisas=[], vazios=[], ambientes=[], vaos=[], escadas=[], guardas=[], coberturas=[], externos=[], divergencias=[]); DU = []
for i, (pav, W) in enumerate(J.items()):
    PA, VA, AB, vaz = planta(pav, W); C["pavimentos"].append(dict(id=pav, nome=pav.capitalize(), piso=None, pe=None)); C["paredes"] += PA; C["vaos"] += [q for q, _ in VA]; C["ambientes"] += [{k: v for k, v in q.items() if k != "_area"} for q, *_ in AB]; DU += [f"{q['id']}: {t}" for q, dv in VA for t in dv]+[f"{q['id']}: {t}" for q, dv, _ in AB for t in dv]+[f"{pav}: espaco fechado de {c.area:.2f} m2 sem nome perto de ({c.representative_point().x:.2f}, {c.representative_point().y:.2f})" for c in vaz]
    ok = sum(1 for q, dv, c in AB if c is not None and not dv); print(f"{pav}: {len(PA)} paredes, {len(VA)} vaos, {len(AB)} ambientes ({ok} com area conferida)")
s = op("--saida", os.path.join(cad.RAIZ, "projeto", "casa.rascunho.json")); C["notas"] = dict(origem=OR, duvidas=DU, falta="niveis (piso e pe-direito) de cada pavimento nos cortes, norte, lote, escadas, vazios, guarda-corpos, cobertura, area externa; sentido de abertura das portas se o padrao nao servir")
t = json.dumps(C, ensure_ascii=False, indent=1); t = re.sub(r"\[\s*((?:-?[\d.]+,\s*)*-?[\d.]+)\s*\]", lambda m: "["+re.sub(r"\s+", " ", m.group(1))+"]", t); t = re.sub(r"\n   (?=\S)", " ", t).replace("\n  }", " }").replace("{ ", "{"); json.loads(t); open(s, "w", encoding="utf-8").write(t); print("rascunho em", os.path.relpath(s, cad.RAIZ), f"| {len(DU)} duvidas (em notas.duvidas); veja dados/img/esboco_*.png")
