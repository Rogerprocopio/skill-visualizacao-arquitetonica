"""Le projeto/casa.json (arquitetura) e projeto/decoracao.json (acabamentos, moveis, luzes) e deriva o que os outros modulos usam.

Convencoes: metros; x para a direita, y para o fundo, z para cima; a frente do lote fica em y minimo (a rua passa em y negativo).
Um plano vertical e descrito por (nx, ny, d): n = normal para fora da alvenaria, d = n.p. A coordenada ao longo dele e s = t.p, com t = (-ny, nx)."""
import copy, hashlib, json, math, os
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(AQUI)
PROJ = os.environ.get("CASA_PROJETO", os.path.join(RAIZ, "projeto"))
_le = lambda n: json.load(open(os.path.join(PROJ, n), encoding="utf-8")) if os.path.exists(os.path.join(PROJ, n)) else {}
CASA = _le("casa.json"); DEC = _le("decoracao.json")

class Erro(Exception): pass

def polys(g):
    if g.is_empty: return []
    if not g.is_valid: g = shapely.make_valid(g)
    return [g] if isinstance(g, Polygon) and g.area > 1e-5 else [p for p in getattr(g, "geoms", []) if isinstance(p, Polygon) and p.area > 1e-5]

def forma(q, onde=""):
    """poligono a partir de {"ret": [x0,y0,x1,y1]} | {"poligono": [[x,y],...]} | {"rets": [...]} | {"eixo": [x0,y0,x1,y1], "esp": e}"""
    if "ret" in q: x0, y0, x1, y1 = q["ret"]; return box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
    if "rets" in q: return unary_union([box(*r) for r in q["rets"]])
    if "poligono" in q:
        p = Polygon(q["poligono"]); return p if p.is_valid else p.buffer(0)
    if "eixo" in q:
        x0, y0, x1, y1 = q["eixo"]; L = math.hypot(x1-x0, y1-y0)
        if L < 1e-3: raise Erro(f"parede sem comprimento {onde}: {q}")
        ux, uy = (x1-x0)/L, (y1-y0)/L; e = q.get("esp", .15)/2; k = e if q.get("cantos", True) else 0   # prolonga meia espessura para fechar os cantos
        a, b = (x0-ux*k, y0-uy*k), (x1+ux*k, y1+uy*k); return Polygon([(a[0]+uy*e, a[1]-ux*e), (b[0]+uy*e, b[1]-ux*e), (b[0]-uy*e, b[1]+ux*e), (a[0]-uy*e, a[1]+ux*e)])
    raise Erro(f"sem geometria (ret, rets, poligono ou eixo) {onde}: {q}")

# ------------------------------------------------------------------ terreno
def _superficie(pts):
    """z(x, y): plano de melhor ajuste + residuo interpolado pelo inverso da distancia"""
    P = np.array(pts, float); A = np.column_stack([P[:, 0], P[:, 1], np.ones(len(P))])
    c = np.linalg.lstsq(A, P[:, 2], rcond=None)[0] if len(P) >= 3 else np.array([0, 0, P[:, 2].mean()]); R = P[:, 2]-A @ c; liso = len(P) < 4 or np.abs(R).max() < .02
    def z(x, y):
        x, y = np.asarray(x, float), np.asarray(y, float); b = c[0]*x+c[1]*y+c[2]
        if not liso: d = 1/((x[..., None]-P[:, 0])**2+(y[..., None]-P[:, 1])**2+.05)**1.5; b = b+(d*R).sum(-1)/d.sum(-1)
        return float(b) if b.ndim == 0 else b
    return z
_t = CASA.get("terreno", {}); TERRENO = _superficie(_t["pontos"]) if _t.get("pontos") else _superficie([[0, 0, _t.get("z", -3.0*CASA.get("andar", 0)-.15 if CASA.get("tipo") == "apartamento" else -.15)]])      # apartamento: "andar" poe a rua la embaixo

# ------------------------------------------------------------------ pavimentos
class Pav:
    def __repr__(s): return f"<{s.id} {s.piso:+.2f}>"

class Amb:
    def __repr__(s): return f"<{s.id} {s.area:.2f} m2>"

class Vao: pass

PAV, AMB, VAOS = [], {}, []
LAJE = CASA.get("laje_cobertura", .12)
for i, q in enumerate(sorted(CASA.get("pavimentos", []), key=lambda p: p["piso"])):
    p = Pav(); p.i, p.id, p.nome, p.piso, p.pe, p.q = i, q["id"], q.get("nome", q["id"]), float(q["piso"]), float(q.get("pe", 2.7)), q; PAV.append(p)
for p in PAV:
    cima = PAV[p.i+1] if p.i+1 < len(PAV) else None; p.teto = p.piso+p.pe                      # teto = face de baixo da laje de cima
    p.topo = cima.piso if cima else round(p.teto+LAJE, 4)                                       # topo = face de cima da laje de cima
    if p.topo < p.teto+.02: raise Erro(f"{p.id}: piso {p.piso} + pe-direito {p.pe} passa do piso de cima ({p.topo})")
    p.corte = round(p.piso+min(2.3, p.pe-.18), 4)
PORID = {p.id: p for p in PAV}
CAMADAS = [p.id for p in PAV]+["cob", "ext", "muro"]; camada_cima = lambda p: PAV[p.i+1].id if p.i+1 < len(PAV) else "cob"
def _pav(q, onde):
    if q.get("pav") not in PORID: raise Erro(f"{onde}: pavimento '{q.get('pav')}' nao existe em pavimentos")
    return PORID[q["pav"]]

for p in PAV: p.paredes, p.muretas, p.vaos, p.divisas, p.vazio = [], [], [], [], []
for w in CASA.get("paredes", []):
    p = _pav(w, "parede"); g = forma(w, "da parede"); (p.muretas if w.get("alt") and w["alt"] < p.pe-.2 else p.paredes).append((g, w))
for w in CASA.get("pilares", []):
    p = _pav(w, "pilar"); x, y = w["em"]
    if w.get("raio"): continue
    a, b = w.get("lado", [.2, .2]); g = shapely.affinity.rotate(box(x-a/2, y-b/2, x+a/2, y+b/2), w.get("rot", 0)); p.paredes.append((g, w))
for d in CASA.get("divisas", []): _pav(d, "divisa").divisas.append(LineString([d["de"], d["ate"]]))
for d in CASA.get("vazios", []): _pav(d, "vazio").vazio.append(forma(d, "do vazio"))
for p in PAV:
    p.vazio = unary_union(p.vazio) if p.vazio else Polygon(); p.alv = unary_union([g for g, _ in p.paredes]) if p.paredes else Polygon()
    W = unary_union([p.alv, *[g for g, w in p.muretas if w.get("divide")], *[d.buffer(.0005, cap_style=2) for d in p.divisas]]) if p.paredes else Polygon()
    p.celas = [c for ring in [r for g in polys(W) for r in g.interiors] for c in polys(Polygon(ring).difference(W))]      # espacos fechados por paredes e divisas

for q in CASA.get("ambientes", []):
    p = _pav(q, f"ambiente {q.get('id')}"); a = Amb(); a.id, a.nome, a.pav, a.q = q["id"], q.get("nome", q["id"]), p, q
    if a.id in AMB: raise Erro(f"ambiente repetido: {a.id}")
    if any(k in q for k in ("ret", "rets", "poligono")): a.poly = forma(q, a.id).difference(p.alv)
    elif "ponto" in q:
        c = [c for c in p.celas if c.contains(Point(q["ponto"]))]
        if not c: raise Erro(f"ambiente {a.id}: o ponto {q['ponto']} nao esta num espaco fechado por paredes/divisas em '{p.id}' (use \"poligono\" ou acrescente uma divisa)")
        a.poly = c[0].buffer(.0006, join_style=2).difference(p.alv)
    else: raise Erro(f"ambiente {a.id}: informe ponto, ret ou poligono")
    a.poly = shapely.set_precision(max(polys(a.poly), key=lambda g: g.area) if len(polys(a.poly)) > 1 and "rets" not in q else a.poly, 1e-4)
    a.chao = a.poly.difference(p.vazio); a.area = a.chao.area; a.externo = bool(q.get("externo")); a.z = round(p.piso+q.get("cota", 0), 4); a.duplo = bool(q.get("duplo")); a.escada = bool(q.get("escada"))
    a.forro = round(q["forro"], 4) if "forro" in q else round(a.z+q["pe"], 4) if "pe" in q else p.teto
    if a.duplo and p.i+1 < len(PAV): a.forro = PAV[p.i+1].teto
    AMB[a.id] = a
for p in PAV:
    p.ambs = [a for a in AMB.values() if a.pav is p]
    if "contorno" in p.q: g = Polygon(p.q["contorno"])
    else:
        g = unary_union([p.alv, *[a.poly.buffer(.002, join_style=2) for a in p.ambs], *[m for m, _ in p.muretas]]); g = unary_union([Polygon(h.exterior) for h in polys(g)])
    p.cheio = shapely.set_precision(g, 1e-4); p.contorno = p.cheio.difference(p.vazio)

ELEVADOS = [a for a in AMB.values() if a.pav is PAV[-1] and a.forro > a.pav.teto+.05] if PAV else []      # pe-direito maior no ultimo pavimento

# ------------------------------------------------------------------ vaos
def amb_em(p, x, y, folga=0.0):
    m = None
    for a in p.ambs:
        d = a.poly.distance(Point(x, y))
        if d <= folga and (m is None or d < m[0]): m = (d, a)
    return m and m[1]

for k, q in enumerate(CASA.get("vaos", [])):
    p = _pav(q, f"vao {q.get('id', k)}"); v = Vao(); v.id, v.pav, v.tipo, v.q = q.get("id", f"V{k+1}"), p, q.get("tipo", "janela"), q; pt = Point(q["em"])
    if not p.paredes: raise Erro(f"vao {v.id}: '{p.id}' nao tem paredes")
    g, w = min(p.paredes, key=lambda t: t[0].distance(pt)+t[0].centroid.distance(pt)*1e-4)
    if g.distance(pt) > .15: raise Erro(f"vao {v.id}: o centro {q['em']} esta a {g.distance(pt):.2f} m da parede mais proxima")
    r = np.array(g.minimum_rotated_rectangle.exterior.coords)[:4]; e = [r[1]-r[0], r[2]-r[1]]; L = [np.linalg.norm(x) for x in e]; j = int(L[1] > L[0])
    if q.get("dir"): u = np.array(q["dir"], float); u /= np.linalg.norm(u)
    else: u = e[j]/L[j]
    if u[0] < -1e-6 or (abs(u[0]) < 1e-6 and u[1] < 0): u = -u
    n = np.array([-u[1], u[0]]); c = r.mean(0); m = np.array(q["em"], float); m = m+n*((c-m) @ n); esp = min(L) if not q.get("esp") else q["esp"]
    v.c, v.u, v.n, v.esp = m, u, n, float(esp); v.larg = float(q["larg"]); v.alt = float(q.get("alt", 2.1)); v.z0 = round(p.piso+q.get("cota", 0)+q.get("peitoril", 0), 4); v.z1 = round(v.z0+v.alt, 4); h = esp/2+.02
    v.planta = Polygon([m-u*v.larg/2-n*h, m+u*v.larg/2-n*h, m+u*v.larg/2+n*h, m-u*v.larg/2+n*h]); v.ang = math.degrees(math.atan2(u[1], u[0]))
    v.lado = {}
    for s in (1, -1): v.lado[s] = next((a for d in (.08, .2, .35) for a in [amb_em(p, *(m+n*s*(esp/2+d)))] if a), None)
    dentro = [s for s in (1, -1) if v.lado[s] is not None and not v.lado[s].externo]; v.fora = 0 if len(dentro) == 2 else -dentro[0] if dentro else (1 if v.lado[1] is None else -1)   # +1/-1: lado externo; 0: entre dois ambientes
    v.amb = v.lado[dentro[0]] if dentro else v.lado[1] or v.lado[-1]; v.entrada = bool(q.get("entrada")); v.verga = q.get("verga", True)
    p.vaos.append(v); VAOS.append(v)

# ------------------------------------------------------------------ lote, orientacao e sol
LOTE = Polygon(CASA["lote"]) if CASA.get("lote") else None
CHAO = unary_union([p.cheio for p in PAV]) if PAV else Polygon(); CAIXA = (LOTE or CHAO.buffer(1.5, join_style=2)).bounds if PAV else (0, 0, 1, 1)
MEIO = (CAIXA[0]+CAIXA[2])/2, (CAIXA[1]+CAIXA[3])/2
APTO = CASA.get("tipo") == "apartamento"; ENT = CASA.get("entorno", {}); ENT = {"tipo": ENT} if isinstance(ENT, str) else ENT; ENT.setdefault("tipo", "cidade" if APTO else "urbano")
NORTE = CASA.get("norte", 90)                 # direcao do norte no desenho, em graus a partir de +x (anti-horario)
_sul = CASA.get("hemisferio", "sul") == "sul"
def _sol(bussola, el): return dict(az=round(((NORTE-bussola+180) % 360)-180, 1), el=el)
SOL = {"dia": _sol(55 if _sul else 145, 50), "tarde": _sol(285, 11)}
for k, s in DEC.get("sol", {}).items(): SOL[k] = _sol(s["bussola"], s.get("el", SOL[k]["el"])) if "bussola" in s else {**SOL[k], **s}

def assinatura():
    """hash da arquitetura: muda so quando casa.json muda de fato (espacos e ordem das chaves nao contam; notas tambem nao)"""
    c = {k: v for k, v in copy.deepcopy(CASA).items() if k not in ("notas", "nome", "divergencias")}; return hashlib.sha256(json.dumps(c, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]
TRAVA = os.path.join(PROJ, ".arquitetura.lock")
def confere_trava():
    """a arquitetura aprovada nao muda sozinha durante o refinamento (etapa 4)"""
    if not os.path.exists(TRAVA): return None
    t = json.load(open(TRAVA)); return t["hash"] == assinatura()

def acab(tipo, a=None, padrao=None):
    """acabamento de um ambiente: decoracao.ambientes[id][tipo] > casa.ambientes[].tipo > decoracao.acabamentos[tipo]"""
    A = DEC.get("acabamentos", {})
    if a is not None:
        r = DEC.get("ambientes", {}).get(a.id, {}).get(tipo, a.q.get(tipo))
        if r: return r
        k = f"{tipo}_externo" if a.externo else f"{tipo}_molhado" if a.q.get("molhado") else tipo
        if k in A: return A[k]
    return A.get(tipo, padrao)

def intervalos(n, d, off, g):
    """trechos (s0, s1) em que a reta paralela ao plano (n, d), afastada 'off', cruza o poligono g"""
    t = np.array([-n[1], n[0]]); o = np.array(n)*(d+off); x0, y0, x1, y1 = g.bounds; c = np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]]) @ t; q = np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]]) @ np.array(n)
    if d+off < q.min()-1e-6 or d+off > q.max()+1e-6: return []
    r = g.intersection(LineString([o+t*(c.min()-1), o+t*(c.max()+1)])); out = []
    for l in getattr(r, "geoms", [r]):
        if l.geom_type == "LineString" and l.length > 1e-4: s = np.array(l.coords) @ t; out.append((float(s.min()), float(s.max())))
    return sorted(out)

def decompoe(g, menor=.15):
    """poligono -> retangulos alinhados aos eixos (exato para plantas ortogonais; escadinha de ~15 cm nas bordas inclinadas)"""
    out = []
    for p in polys(shapely.simplify(g, 5e-4)):
        an = [r for r in [p.exterior, *p.interiors]]; X, Y = set(), set(); torto = []
        for r in an:
            c = np.round(np.array(r.coords), 4)
            for a, b in zip(c[:-1], c[1:]):
                X |= {a[0], b[0]}; Y |= {a[1], b[1]}
                if min(abs(a[0]-b[0]), abs(a[1]-b[1])) > .02: torto.append((a, b))
        for a, b in torto:
            for S, k in ((X, 0), (Y, 1)): S |= set(np.round(np.linspace(a[k], b[k], max(2, int(abs(a[k]-b[k])/menor)+2)), 4))
        X, Y = sorted(X), sorted(Y); X = [x for i, x in enumerate(X) if i == 0 or x-X[i-1] > 1e-3]; Y = [y for i, y in enumerate(Y) if i == 0 or y-Y[i-1] > 1e-3]; shapely.prepare(p); lin = []
        for y0, y1 in zip(Y[:-1], Y[1:]):
            L = []
            for x0, x1 in zip(X[:-1], X[1:]):
                if p.contains(Point((x0+x1)/2, (y0+y1)/2)):
                    if L and abs(L[-1][2]-x0) < 1e-6: L[-1][2] = x1
                    else: L.append([x0, y0, x1, y1])
            for q in L:
                j = next((r for r in lin if abs(r[3]-q[1]) < 1e-6 and abs(r[0]-q[0]) < 1e-6 and abs(r[2]-q[2]) < 1e-6), None)
                if j: j[3] = q[3]
                else: lin.append(q)
        out += [tuple(q) for q in lin]
    return out
