"""Area externa: terreno, pisos, jardins, decks, rampas, degraus, piscina, muros, portoes e entorno (rua, calcadas, vizinhos ou cidade)."""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

import casa as K
from casa import CASA, DEC, PAV, TERRENO, polys
from geo import Malha, campo, caixa, cx, disco, junta, malha_reg, quadri, reta, Reg

CX0, CY0, CX1, CY1 = K.CAIXA; ESP_BORDA = .30; NATURAL = {"jardim": "grama", "terra": "terra", "seixo": "seixo"}; PADRAO = {"piso": "porc_externo", "deck": "deck", "rampa": "paralelo", "degraus": "concreto_claro", **NATURAL}

def _pavs_no_nivel(z):
    """projecao da casa que ocupa o solo na cota z (pavimentos bem acima nao contam: ha espaco livre embaixo)"""
    return unary_union([p.cheio for p in PAV if p.piso-1.5 < z < p.topo-.3] or [Polygon()])

# ------------------------------------------------------------------ regioes do solo: cada ponto do lote pertence a uma so (a primeira da lista vence)
REGIOES, PISCINAS = [], []      # dicts: g (poligono), z (funcao), mat, tipo
def _poe_reg(g, z, mat, tipo, q):
    c = g.representative_point(); h = _pavs_no_nivel(float(z(c.x, c.y))); g = g.difference(h) if h.is_empty else g.union(g.buffer(.05, join_style=2).intersection(h.buffer(.05, join_style=2))).difference(h)      # fecha a fresta entre o piso e a parede
    for r in REGIOES: g = g.difference(r["g"])
    g = shapely.set_precision(g, 1e-4)
    if polys(g): REGIOES.append(dict(g=g, z=z, mat=mat, tipo=tipo, q=q))
for _q in CASA.get("externos", []):
    _t = _q["tipo"]; _m = _q.get("mat", PADRAO.get(_t, "porc_externo"))
    if _t in ("muro", "guarda", "pergolado"): continue
    if _t == "piscina":
        _g = K.forma(_q, "da piscina"); _z = float(_q.get("z", TERRENO(*_g.centroid.coords[0]))); _b = _q.get("borda", ESP_BORDA); PISCINAS.append(dict(g=_g, z=_z, q=_q)); REGIOES.append(dict(g=_g, z=(lambda x, y, c=_z: c), mat=None, tipo="agua", q=_q)); _poe_reg(_g.buffer(_b, join_style=2), (lambda x, y, c=_z+.02: c), _q.get("mat_borda", "quartzo"), "piso", _q)
    elif _t == "degraus":       # de/ate: centro da primeira e da ultima borda; z0 -> z1 em n degraus
        _p, _r = np.array(_q["de"], float), np.array(_q["ate"], float); _L = np.linalg.norm(_r-_p); _u = (_r-_p)/_L; _v = np.array([-_u[1], _u[0]])*_q["larg"]/2; _n = _q["n"]
        for _i in range(_n):
            _a, _c = _p+_u*_L*_i/_n, _p+_u*_L*(_i+1)/_n; _h = _q["z0"]+(_q["z1"]-_q["z0"])*((_i+1)/_n if _q["z1"] > _q["z0"] else _i/_n); _poe_reg(Polygon([_a-_v, _c-_v, _c+_v, _a+_v]), (lambda x, y, c=_h: c), _m, "degrau", _q)
    else:
        _z = K._superficie(_q["pontos"]) if "pontos" in _q else (lambda x, y, c=float(_q["z"]): c) if "z" in _q else TERRENO; _poe_reg(K.forma(_q, f"de externo {_t}"), _z, _m, _t, _q)
if K.LOTE is not None and not K.APTO:
    _g = K.LOTE.difference(unary_union([p.cheio for p in PAV if float(TERRENO(*p.cheio.representative_point().coords[0])) > p.piso-1.5]))
    for _r in REGIOES: _g = _g.difference(_r["g"])
    if polys(_g): REGIOES.append(dict(g=shapely.set_precision(_g, 1e-4), z=TERRENO, mat=CASA.get("terreno", {}).get("mat", "grama"), tipo="jardim", q={}))
for _r in REGIOES: shapely.prepare(_r["g"])

# ------------------------------------------------------------------ rua (a frente do lote e y minimo)
ENT = K.ENT; URB = ENT["tipo"] == "urbano" and K.LOTE is not None; YF = CY0; CAL, RUA = ENT.get("calcada", 2.0), ENT.get("rua", 8.0); VIZ = 34
_zf = lambda x: float(TERRENO(min(max(x, CX0-VIZ), CX1+VIZ), YF)); rua = lambda x: _zf(x)-.15
def fora(x, y):
    """terreno alem do lote: acompanha a inclinacao ate 30 m e depois amansa; plano do outro lado da rua"""
    X, Y = np.clip(x, CX0-30, CX1+30), np.clip(y, CY0 if URB else CY0-30, CY1+30); return TERRENO(X, Y)
def solo(x, y):
    """cota do chao, com as obras externas"""
    p = Point(x, y)
    for r in REGIOES:
        if r["g"].intersects(p): return float(r["z"](x, y))
    if URB and y < YF: return _zf(x) if y > YF-CAL else rua(x)
    return float(fora(x, y))
def dentro_de_casa(x, y, z): return any(p.piso-1.5 < z < p.topo-.3 and p.cheio.contains(Point(x, y)) for p in PAV)

# ------------------------------------------------------------------ desenho
def terreno_e_pisos(C):
    for r in REGIOES:
        if r["tipo"] == "agua": continue
        nat = r["mat"] in NATURAL.values(); g = r["g"]; c = g.representative_point(); z0 = float(r["z"](c.x, c.y)); plano = r["tipo"] in ("degrau",) or ("z" in r["q"] and "pontos" not in r["q"]) or r["tipo"] == "piso" and "borda" in str(r["q"].get("tipo"))
        rot = r["mat"].startswith(("deck", "piso_madeira")) ^ bool(r["q"].get("gira")); d = r["q"].get("dens", min(1.0, .45+8/max(g.area, 8)))
        if nat: zf = (lambda x, y, f=r["z"]: float(f(x, y))+.02*math.sin(x*4.1+y*2.3)*math.cos(y*3.7-x)); C.relevo(g, zf, r["mat"], "ext", "ext", passo=.35 if g.area < 80 else .5, atlas="A3", dens=d*.9)
        elif plano or r["tipo"] == "piso": C.hor(g, z0, True, r["mat"], "ext", "ext", atlas="A3", dens=d, rot=rot) if max(abs(float(r["z"](x, y))-z0) for q in polys(g) for x, y in q.exterior.coords) < .004 else C.relevo(g, r["z"], r["mat"], "ext", "ext", passo=.5, atlas="A3", dens=d)
        else: C.relevo(g, r["z"], r["mat"], "ext", "ext", passo=.5, atlas="A3", dens=d, rot=rot)
        lat = r["q"].get("mat_lateral", r["mat"] if r["tipo"] == "degrau" else "concreto_claro" if not nat else "pedra_clara")      # arrimos e espelhos: do nivel mais alto ate o vizinho mais baixo
        for q in polys(g):
            for an, s0 in ((q.exterior, 1), *((i, -1) for i in q.interiors)):
                co = list(an.coords); co = co if (an.is_ccw == (s0 > 0)) else co[::-1]
                for (xa, ya), (xb, yb) in zip(co[:-1], co[1:]):
                    L = math.hypot(xb-xa, yb-ya)
                    if L < .03: continue
                    n = np.array([(yb-ya)/L, (xa-xb)/L]); t = np.array([-n[1], n[0]]); S = np.linspace(0, L, max(2, int(L/.35)+2)); A = []
                    for s in S:
                        sc = min(max(s, .01), L-.01); x, y = xa+(xb-xa)*sc/L, ya+(yb-ya)*sc/L; h = float(r["z"](x, y)); w = np.array([x, y])+n*.03; v = h if dentro_de_casa(*w, h) else min(h, solo(*w)); A.append((float(t @ np.array([xa+(xb-xa)*s/L, ya+(yb-ya)*s/L])), h, v))
                    if max(h-v for _, h, v in A) > .015: C.plano(n, float(n @ np.array([xa, ya])), Polygon([(s, v-.06) for s, _, v in A]+[(s, h) for s, h, _ in A[::-1]]).buffer(0), lat, "ext", "ext", atlas="A3", dens=.6)

def piscinas(C):
    for w in PISCINAS:
        g, z, q = shapely.geometry.polygon.orient(w["g"], 1), w["z"], w["q"]; m = q.get("mat", "pastilha"); prof = q.get("prof", 1.4); zf = z-prof; k = dict(atlas="A3", dens=1.0); pr = q.get("prainha"); pg = K.forma(pr).intersection(g) if pr else Polygon(); zp = z-.05-(pr or {}).get("prof", .35); fundo = g.difference(pg)
        C.hor(fundo, zf, True, m, "ext", "ext", **k); C.hor(pg, zp, True, m, "ext", "ext", **k)
        for P, zb in ((fundo, zf), (pg, zp)):
            for p in polys(P):
                co = list(shapely.geometry.polygon.orient(p, 1).exterior.coords)
                for (xa, ya), (xb, yb) in zip(co[:-1], co[1:]):
                    L = math.hypot(xb-xa, yb-ya)
                    if L < .01: continue
                    n = (-(yb-ya)/L, (xb-xa)/L); d = n[0]*xa+n[1]*ya; mid = Point((xa+xb)/2-n[0]*.02, (ya+yb)/2-n[1]*.02); topo = z+.02 if not g.contains(mid) else (zp if zb < zp else None)
                    if topo is None: continue
                    s = sorted((-n[1]*xa+n[0]*ya, -n[1]*xb+n[0]*yb)); C.plano(n, d, box(s[0], zb, s[1], topo), m, "ext", "ext", **k)
        P, N, tx, _, T = malha_reg(Reg(g, (0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), "agua", "ext", "ext", zf=lambda x, y: z-.05, passo=.25)); C.add(Malha(P, N, tx, T), "agua", "ext", "ext", "A")
        r = g.minimum_rotated_rectangle; co = np.array(r.exterior.coords)[:4]; e = [co[1]-co[0], co[2]-co[1]]; j = int(np.linalg.norm(e[1]) > np.linalg.norm(e[0])); u = e[j]; Lg = np.linalg.norm(u); nn = np.array([-u[1], u[0]])/Lg; o = co[j]; c = np.array(g.centroid.coords[0]); nn = nn if (c-o) @ nn > 0 else -nn
        for t in np.linspace(0, 1, max(2, int(Lg/2.2))+2)[1:-1]:          # refletores subaquaticos no lado maior
            x, y = o+u*t+nn*.012
            if not fundo.buffer(.05).contains(Point(x, y)): continue
            C.add(disco(.09, 20).graus(-90, "x").graus(math.degrees(math.atan2(nn[1], nn[0]))-90).mover(x, y, z-.6), "led_agua", "ext", "ext", "E"); C.luz(tipo="spot", pos=(x+nn[0]*.05, y+nn[1]*.05, z-.6), dire=(nn[0], nn[1], -.05), ang=140, pot=34, cor="agua", raio=.08)

def _ripas(L, z0, z1, passo=.065, w=.045, e=.03):
    n = max(1, int(L/passo)); d = (L-n*passo)/2; return [cx(-L/2+d+i*passo+(passo-w)/2, -e/2, z0, -L/2+d+i*passo+(passo+w)/2, e/2, z1, sub=.4) for i in range(n)]+[cx(-L/2, -.022, z0, L/2, .022, z0+.05), cx(-L/2, -.022, z1-.05, L/2, .022, z1)]

def muros(C):
    """muro: pts [[x,y],...], alt acima do solo (ou topo: cota fixa), esp, mat, frente (camada ocultavel), vaos [{em, larg, alt, tipo: social|carro}]"""
    for i, q in enumerate(q for q in CASA.get("externos", []) if q["tipo"] == "muro"):
        cam = "muro" if q.get("frente") else "ext"; e = q.get("esp", .15)/2; mt = q.get("mat", "branco_muro"); tp = q.get("mat_topo", "pedra_clara")
        for (xa, ya), (xb, yb) in zip(q["pts"][:-1], q["pts"][1:]):
            L = math.hypot(xb-xa, yb-ya); u = np.array([xb-xa, yb-ya])/L; n = np.array([u[1], -u[0]]); o = np.array([xa, ya]); cortes = [(0, L)]; por = []
            for v in q.get("vaos", []):
                s = (np.array(v["em"])-o) @ u
                if abs((np.array(v["em"])-o) @ n) < .4 and -.1 < s < L+.1: por.append((s, v)); cortes = [t for a, b in cortes for t in ((a, min(b, s-v["larg"]/2)), (max(a, s+v["larg"]/2), b)) if t[1]-t[0] > .02]
            alto = lambda s: q["topo"] if "topo" in q else solo(*(o+u*s+n*(e+.05)))*.5+solo(*(o+u*s-n*(e+.05)))*.5+q.get("alt", 2.0)
            for a, b in cortes:
                a_, b_ = (a-e if a == 0 else a), (b+e if b == L else b); S = np.linspace(a_, b_, max(2, int((b_-a_)/1.0)+2)); T = [alto(min(max(s, 0), L)) for s in S]
                for sg in (1, -1):
                    m = n*sg; d = float(m @ o)+e; t = np.array([-m[1], m[0]]); pts = [(float(t @ (o+u*s)), solo(*(o+u*min(max(s, 0), L)+m*(e+.05)))-.25, h) for s, h in zip(S, T)]; C.plano(m, d, Polygon([(s, z) for s, z, _ in pts]+[(s, h) for s, _, h in pts[::-1]]).buffer(0), q.get("mat_fora", mt) if (sg > 0) == bool(q.get("fora_direita", True)) else mt, "ext", cam, atlas="A3", dens=.45)
                for s0, s1, h0, h1 in zip(S[:-1], S[1:], T[:-1], T[1:]): p = lambda s, k, h: (*(o+u*s+n*k), h); C.quad(p(s0, e, h0), p(s1, e, h1), p(s1, -e, h1), p(s0, -e, h0), tp, "ext", cam, atlas="A3", dens=.4)
                for s, sg in ((a_, -1), (b_, 1)): m = u*sg; w = o+u*s; t = np.array([-m[1], m[0]]); c = float(t @ w); C.plano(m, float(m @ w), box(c-e, solo(*w)-.25, c+e, alto(min(max(s, 0), L))), mt, "ext", cam, atlas="A3", dens=.4)
                nn = 1 if min(abs(u)) < .02 else max(1, int((b_-a_)/.4))
                for j in range(nn): p0, p1 = o+u*(a_+(b_-a_)*j/nn), o+u*(a_+(b_-a_)*(j+1)/nn); k = np.abs(n)*e; C.colide(*(np.minimum(p0, p1)-k), min(solo(*p0), solo(*p1))-1, *(np.maximum(p0, p1)+k), max(alto(0), alto(L))); C.colisores[-1] = (*C.colisores[-1], 1) if cam == "muro" else C.colisores[-1]
            for j, (s, v) in enumerate(por):
                w = o+u*s; ang = math.degrees(math.atan2(u[1], u[0])); al = v.get("alt", 2.1); lg = v["larg"]; carro = v.get("tipo") == "carro"; z = solo(*w)+.04; nome = f"portao_{i}_{j}"; ms = _ripas(lg-.02, 0, al); mp = v.get("mat", "aluminio")
                C.add(junta(ms).graus(ang).mover(w[0], w[1], z), mp, "ext", cam, f"V:{nome}"); topo = alto(s)
                if topo > z+al+.12: C.add(junta(_ripas(lg, 0, topo-z-al-.02)).graus(ang).mover(w[0], w[1], z+al+.02), mp, "ext", cam)
                C.portas[nome] = dict(tipo="desliza", c=[*map(float, w), z], d=[*map(float, u*(-1 if s > L/2 else 1)*lg*.97), 0], larg=lg, esp=.2, u=[*map(float, u)], alt=al, camada=cam) if carro else dict(tipo="giro", h=[*map(float, w-u*lg/2), z], ang=86, c=[*map(float, w), z], u=[*map(float, u)], larg=lg, esp=.2, alt=al, camada=cam)
    for q in CASA.get("externos", []):
        if q["tipo"] == "guarda":
            from arquitetura import guarda
            guarda(C, [(x, y, q["z"] if "z" in q else solo(x, y)) for x, y in q["pts"]], q.get("alt", 1.1), "ext", "ext", q.get("estilo", "vidro"))

# ------------------------------------------------------------------ entorno
VIZINHAS = []; ALT_VIZ = 6.58
if URB and ENT.get("vizinhos", True):
    _w = 11.0
    for _k in (1, 2): VIZINHAS += [(CX1+2.0+(_k-1)*(_w+3), CY0+4.5, CX1+2.0+(_k-1)*(_w+3)+_w-1, CY0+17, float(fora(CX1+7, CY0+5))+.1, -1), (CX0-2.0-(_k-1)*(_w+3)-_w+1, CY0+4.5, CX0-2.0-(_k-1)*(_w+3), CY0+17, float(fora(CX0-7, CY0+5))+.1, -1)]
    VIZINHAS += [(_x, YF-2*CAL-RUA-17, _x+11.5, YF-2*CAL-RUA-5.5, rua(_x+6)+.35, 1) for _x in np.arange(K.MEIO[0]-36, K.MEIO[0]+30, 14.7)]
LIM = (CX0-VIZ, YF-2*CAL-RUA-(38 if URB else 30), CX1+VIZ, CY1+40)      # borda da malha de terreno; dali para fora o visualizador continua com serras

def _casa_vizinha(C, x0, y0, x1, y1, zf, frente, mats, seed, alt=6.2):
    """volume neutro de contexto, sem relacao com casas reais. frente: +1 olha para +y, -1 para -y"""
    g = np.random.default_rng(seed); A, B = mats; W, L = x1-x0, y1-y0; zm = zf+3.1; f = y1 if frente > 0 else y0; t = f-frente*L*.22; lo, hi = min(t, y0 if frente > 0 else y1), max(t, y0 if frente > 0 else y1); k = dict(sub=1.8)
    ms = [cx(x0, y0, zf-4.5, x1, y1, zm, **k), cx(x0-.5, min(f+frente*.9, lo), zm, x1+.5, max(f+frente*.9, hi), zm+.32, **k)]; corte = x0+W*g.uniform(.45, .62); up = [cx(x0+.15, lo, zm+.32, corte+.4, hi, zf+alt, **k), cx(x0-.35, lo-.35, zf+alt, corte+.9, hi+.35, zf+alt+.38, **k)]
    C.add(junta(ms), A, "ext", "ext"); C.add(junta(up), B, "ext", "ext"); C.add(cx(corte+.5, lo+.2, zm+.32, x1-.1, hi-.2, zm+.32+(alt-3.42)*.6, **k), A, "ext", "ext"); jan, luz = [], []
    def janela(xa, xb, za, zb, yy, sg):
        e = .05; (luz if g.random() < .45 else jan).append(cx(xa, min(yy, yy+sg*e), za, xb, max(yy, yy+sg*e), zb, sub=2)); jan.append(cx((xa+xb)/2-.03, min(yy, yy+sg*.08), za, (xa+xb)/2+.03, max(yy, yy+sg*.08), zb, sub=2))
    for yy, sg, alto in ((y1, 1, y1 == f), (y0, -1, y0 == f)):
        x = x0+.7
        while x < x1-1.6: w = min(g.uniform(1.2, 2.6), x1-.6-x); janela(x, x+w, zf+(.1 if alto and w > 2 else .9), zf+2.4, yy, sg); x += w+g.uniform(.6, 1.5)
    for yy, sg in ((hi, 1), (lo, -1)):
        x = x0+.7
        while x < corte-1.0: w = min(g.uniform(1.2, 2.2), corte-.2-x); janela(x, x+w, zm+.75, zf+alt-.5, yy, sg); x += w+g.uniform(.6, 1.2)
    for xx, sg in ((x0, -1), (x1, 1)):
        for y in np.arange(y0+1.4, y1-1.6, 3.1):
            if g.random() < .7: e = .05; (luz if g.random() < .4 else jan).append(cx(min(xx, xx+sg*e), y, zf+1.2, max(xx, xx+sg*e), y+g.uniform(.6, 1.6), zf+2.3, sub=2))
    C.add(junta(jan), "vizinho_vidro", "ext", "ext")
    if luz: C.add(junta(luz), "janela_acesa", "ext", "ext", "E")

def entorno(C):
    X0, Y0, X1, Y1 = LIM; t = ENT["tipo"]
    if t == "nenhum": return
    if t == "cidade": return cidade(C)
    r = lambda X, Y: .16*(np.sin(X*.31+1.3)*np.cos(Y*.27)+.5*np.sin(X*.73-Y*.61))
    def tn(X, Y): d = np.clip(np.maximum(np.maximum(CX0-X, X-CX1), np.maximum(CY0-Y if not URB else 0, Y-CY1))/6, 0, 1); return fora(X, Y)-.10*np.clip(d*6, 0, 1)-.02+r(X, Y)*d*(np.clip((Y-YF)/3, 0, 1) if URB else 1)
    yf = YF if URB else Y0; ms = [campo(X0, yf, CX0, CY1, tn, .9), campo(CX1, yf, X1, CY1, tn, .9), campo(X0, CY1, X1, Y1, tn, 1.4)]+([] if URB else [campo(CX0, Y0, CX1, CY0, tn, .9)])
    C.add(junta(ms), ENT.get("mat", "campo"), "ext", "ext")
    if not URB: return
    perto = (CX0-6, CX1+6); a, b = YF-CAL, YF-CAL-RUA; vag = [v for q in CASA.get("externos", []) if q["tipo"] == "muro" for v in q.get("vaos", []) if v.get("tipo") == "carro" and abs(v["em"][1]-YF) < 1]
    def zc(x, y):                         # calcada: rebaixada na entrada de carros
        k = max([0]+[min(1, max(0, (v["larg"]/2+.5-abs(x-v["em"][0]))/.5)) for v in vag]); s = min(max((y-a)/CAL, 0), 1); return _zf(x)*(1-k)+(rua(x)*(1-s)+_zf(x)*s)*k-.02*(1-s)
    for xa, xb, d, ps in ((X0, perto[0], .18, 1.2), (*perto, .7, .5), (perto[1], X1, .18, 1.2)):
        C.relevo(box(xa, a+.12, xb, YF), zc, ENT.get("mat_calcada", "calcada"), "ext", "ext", passo=ps, atlas="A3", dens=d); C.relevo(box(xa, a, xb, a+.12), zc, "concreto_claro", "ext", "ext", passo=ps, atlas="A3", dens=d); C.relevo(box(xa, b, xb, a), lambda x, y: rua(x)+.05*(1-((y-(a+b)/2)/(RUA/2))**2), "asfalto", "ext", "ext", passo=1.2, atlas="A3", dens=d*.55); C.relevo(box(xa, b-CAL, xb, b), lambda x, y: rua(x)+.15, "calcada", "ext", "ext", passo=1.5, atlas="A3", dens=d*.5)
        S = np.linspace(xa, xb, max(2, int((xb-xa)/.6))); C.plano((0, -1), -a, Polygon([(s, rua(s)-.05) for s in S]+[(s, zc(s, a)) for s in S[::-1]]).buffer(0), "concreto_claro", "ext", "ext", atlas="A3", dens=.3); C.plano((0, 1), b, Polygon([(-s, rua(s)-.05) for s in S[::-1]]+[(-s, rua(s)+.15) for s in S]).buffer(0), "concreto_claro", "ext", "ext", atlas="A3", dens=.2)
    yo = b-CAL; C.add(campo(X0, Y0, X1, yo, lambda X, Y: np.vectorize(rua)(X)+.12+r(X, Y)*np.clip((yo-Y)/5, 0, 1), 1.4), ENT.get("mat", "campo"), "ext", "ext"); cl, ci = "vizinho_claro", "vizinho_cinza"
    for i, v in enumerate(VIZINHAS): _casa_vizinha(C, *v, ((ci, cl), (cl, ci))[i % 2], 11+i)

def cidade(C):
    """apartamento: predio proprio como volume simples e quadras de predios em volta"""
    zr = float(TERRENO(*K.MEIO)); X0, Y0, X1, Y1 = LIM; r = np.random.default_rng(8); b = K.CHAO.buffer(.0); base = PAV[0].piso-.32
    for q in polys(shapely.simplify(b, .05)):
        co = list(shapely.geometry.polygon.orient(q, 1).exterior.coords); ms = [quadri((*p, zr), (*s, zr), (*s, base), (*p, base), sub=3) for p, s in zip(co[:-1], co[1:])]; C.add(junta(ms), "predio", "ext", "ext")
    C.add(campo(X0-60, Y0-60, X1+60, Y1+60, lambda X, Y: 0*X+zr, 9), "asfalto", "ext", "ext"); mx, my = K.MEIO; n = 0
    for i in range(-3, 4):
        for j in range(-3, 4):
            if i == j == 0: continue
            w, l = r.uniform(13, 20), r.uniform(13, 20); x, y = mx+i*31+r.uniform(-3, 3), my+j*31+r.uniform(-3, 3); h = r.uniform(.35, 1.25)*(PAV[0].piso-zr+6); m = cx(x-w/2, y-l/2, zr, x+w/2, y+l/2, zr+h, sub=4, sem="bc"); C.add(m, "predio" if n % 3 else "predio_b", "ext", "ext"); C.add(cx(x-w/2, y-l/2, zr+h-.02, x+w/2, y+l/2, zr+h+.9, sub=6, sem="b"), "vizinho_claro", "ext", "ext"); n += 1
            VIZINHAS.append((x-w/2, y-l/2, x+w/2, y+l/2, zr+h-ALT_VIZ, 0))

def tudo(C):
    if not hasattr(C, "portas"): C.portas = {}
    terreno_e_pisos(C); piscinas(C); muros(C); entorno(C)
