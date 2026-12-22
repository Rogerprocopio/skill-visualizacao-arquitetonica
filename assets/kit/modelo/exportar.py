"""Junta geometria + iluminacao assada e grava os dados brutos do visualizador (web/bruto/), que web/ferramentas/empacota.mjs comprime.
Tudo o que o navegador precisa saber desta casa (pavimentos, circulacao, planta, cameras, tour, textos) sai daqui, dos arquivos de projeto/.
uso: python modelo/exportar.py [--sem-luz]"""
import json, math, os, pickle, sys
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import casa as K
import externos as X
from casa import AMB, CASA, DEC, PAV, VAOS, decompoe, polys
from arquitetura import ESCADAS
AQ = K.AQUI; SA = os.path.join(AQ, "saida"); BK = os.path.join(SA, "bake"); WEB = os.path.join(AQ, "..", "web"); BR = os.path.join(WEB, "bruto"); os.makedirs(BR, exist_ok=True)
MODOS = ("dia", "tarde", "art"); ATS = ("A0", "A1", "A2", "A3", "A4"); SEM = "--sem-luz" in sys.argv
from mats import MAT; PROJ = lambda n: json.load(open(os.path.join(K.PROJ, n), encoding="utf-8")) if os.path.exists(os.path.join(K.PROJ, n)) else {}
arq = os.path.join(SA, "cena.pkl" if SEM else "cena_bake.pkl")
if not os.path.exists(arq): sys.exit("falta a iluminacao (modelo/saida/cena_bake.pkl). Rode a etapa 'luz' do fluxo, ou use --sem-luz para um rascunho.")
if not SEM and os.path.getmtime(os.path.join(SA, "cena.pkl")) > os.path.getmtime(arq)+1: print("AVISO: a cena mudou depois do bake; o site mostrara a versao assada. Rode a etapa 'luz' para atualizar.")
D = pickle.load(open(arq, "rb")); PH = pickle.load(open(os.path.join(AQ, "acervo", "cache.pkl"), "rb"))["mats"]
s2l = lambda x: np.where(x > .04045, ((x+.055)/1.055)**2.4, x/12.92)
hexl = lambda h: [round(float(v), 5) for v in s2l(np.array([int(h[i:i+2], 16)/255 for i in (1, 3, 5)]))]
r3 = lambda L: [round(float(v), 3) for v in L]
CX0, CY0, CX1, CY1 = K.CAIXA; hx0, hy0, hx1, hy1 = K.CHAO.bounds; YM = (hy0+hy1)/2          # YM separa o exterior da frente do dos fundos
RECT = {a.id: [r for r in decompoe(a.chao) if min(r[2]-r[0], r[3]-r[1]) > .02] for a in AMB.values()}; EXTERNO = {a.id for a in AMB.values() if a.externo}; COBERTA = {a.id for a in AMB.values() if a.externo and a.q.get("coberto") is not False}

# ------------------------------------------------------------------ luz por vertice
LV = {}; nV = sum(len(m["P"]) for m in D["malhas"] if m["tipo"] == "V")
for md in MODOS:
    f = f"{BK}/{md}_V.npy"; a = np.load(f) if os.path.exists(f) and not SEM else None
    if a is None or len(a) != nV: print("aviso: sem luz por vertice", md); a = np.full((nV, 3), .25, np.float32)
    LV[md] = np.nan_to_num(np.clip(a, 0, 60))
def rgbe(c):
    m = c.max(1); e = np.ceil(np.log2(np.maximum(m, 1e-6))); e = np.clip(e, -20, 20); return np.concatenate([np.clip(np.round(c/(2.0**e)[:, None]*255), 0, 255), (e+128)[:, None]], 1).astype(np.uint8)

# ------------------------------------------------------------------ malhas
buf = []; pos = 0
def grava(arr, tipo):
    global pos
    b = np.ascontiguousarray(arr, dtype=tipo).tobytes(); o = pos; buf.append(b); pos += len(b)
    if pos % 4: buf.append(b"\0"*(4-pos % 4)); pos += 4-pos % 4
    return o
y_up = lambda P: np.stack([P[:, 0], P[:, 2], -P[:, 1]], 1); usados = set(); malhas = []; esc_de = lambda mt: MAT.get(mt, {}).get("esc", 1.0) if not mt.startswith("ph:") else 1.0
def emite(nome, tipo, camada, zona, mat, anim, atlas, P, N, UV, UV1, T, E=None):
    uso, inv = np.unique(T, return_inverse=True); T = inv.reshape(-1, 3); P, N, UV = P[uso], N[uso], UV[uso]; UV1 = None if UV1 is None else UV1[uso]; usados.add(mat)
    uv = np.stack([UV[:, 0]/esc_de(mat), 1-UV[:, 1]/esc_de(mat)], 1); uv -= np.floor(uv.mean(0)); d = dict(nome=nome, tipo=tipo, camada=camada, zona=zona, mat=mat, anim=anim, atlas=atlas, nv=len(P), nt=len(T))
    N = np.nan_to_num(N); l = np.linalg.norm(N, axis=1, keepdims=True); N = np.where(l < .1, [0, 0, 1.], N/np.maximum(l, 1e-9))
    d["p"] = grava(y_up(P), "<f4"); d["n"] = grava(y_up(N), "<f4"); d["uv"] = grava(uv, "<f4"); d["i"] = grava(T, "<u4")
    if UV1 is not None: d["uv1"] = grava(UV1, "<f4")
    if E is not None:
        for md in MODOS: d["e_"+md] = grava(rgbe(E[md][uso]), "u1")
    malhas.append(d)
def zona_interna(P, T, N, cam):
    """faces marcadas "ext" que na verdade dao para um ambiente (soleiras, vaos, tampas): devolve o id do ambiente ou "" por triangulo"""
    r = np.full(len(T), "", object); p = K.PORID.get(cam)
    if p is None: return r
    c = P[T].mean(1); n = N[T[:, 0]]; hor = np.abs(n[:, 2]) > .9; q = c+n*np.where(hor, 0, .12)[:, None]; ok = (c[:, 2] > p.piso-.05) & (c[:, 2] < p.teto+.12); best = np.full(len(T), .10)
    for a in p.ambs:
        if a.externo: continue
        for (x0, y0, x1, y1) in RECT[a.id]:
            d = np.hypot(np.maximum(np.maximum(x0-q[:, 0], q[:, 0]-x1), 0), np.maximum(np.maximum(y0-q[:, 1], q[:, 1]-y1), 0)); lim = np.where(hor, best, 1e-6); g = ok & (d < lim) & (hor | (r == "")); r[g] = a.id; best[g & hor] = d[g & hor]
    return r
o = 0; Rp = 7
for m in D["malhas"]:
    tp, zn, cam = m["tipo"], m["zona"], m["camada"]; P, T = m["P"], m["T"]; E = None
    if tp == "V": E = {md: LV[md][o:o+len(P)] for md in MODOS}; o += len(P)
    partes = [(zn, np.ones(len(T), bool))]
    if zn == "ext" or zn is None:   # separa por regiao: frente, fundos e longe (sondas de reflexo e descarte por frustum)
        c = P[T].mean(1); f = c[:, 1] < YM; perto = (c[:, 0] > CX0-Rp) & (c[:, 0] < CX1+Rp) & (c[:, 1] > CY0-13) & (c[:, 1] < CY1+Rp); zi = zona_interna(P, T, m["N"], cam) if tp in "LV" and not m.get("anim") else np.full(len(T), "", object); fo = zi == ""
        partes = [("ext_f", f & perto & fo), ("ext_t", ~f & perto & fo), ("ext_l", ~perto & fo)]+[(k, zi == k) for k in sorted(set(zi)-{""})]
    for z, k in partes:
        if k.any(): emite(f"{tp}|{cam}|{z}|{m['mat']}", tp, cam, z, m["mat"], m.get("anim"), m["atlas"], P, m["N"], m["UV"], m["UV1"], T[k], E)
LI = {md: (np.load(f"{BK}/{md}_I.npz") if os.path.exists(f"{BK}/{md}_I.npz") and not SEM else None) for md in MODOS}
for n, partes in D["prototipos"].items():      # arvores
    k = 0
    for mt, m in partes: E = {md: (LI[md][n][k:k+len(m.P)] if LI[md] is not None and n in LI[md] else np.full((len(m.P), 3), .4)) for md in MODOS}; k += len(m.P); emite(n, "I", "ext", "ext_l", mt, n, None, m.P, m.N, m.UV, None, m.T, E)

# ------------------------------------------------------------------ grama: tufos amostrados nos gramados do lote, com UV do lightmap
r = np.random.default_rng(5); G = []; gr = []
for m in D["malhas"]:
    if m["tipo"] == "L" and m["mat"] == "grama": P, T, U = m["P"], m["T"], m["UV1"]; t = P[T]; gr.append((t, U[T], np.linalg.norm(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]), axis=1)/2))
dens = min(560, 95000/max(1, sum(a.sum() for *_, a in gr)))
for t, u, a in gr:
    n = r.poisson(a*dens); i = np.repeat(np.arange(len(t)), n); w = r.random((len(i), 2)); s = w.sum(1) > 1; w[s] = 1-w[s]; w = np.column_stack([1-w.sum(1), w]); G.append(np.concatenate([(t[i]*w[..., None]).sum(1), (u[i]*w[..., None]).sum(1)], 1))
G = np.concatenate(G) if G else np.zeros((0, 5)); r.shuffle(G); np.concatenate([y_up(G[:, :3]), G[:, 3:]], 1).astype("<f4").tofile(f"{BR}/grama.f32"); print("tufos de grama:", len(G))

# ------------------------------------------------------------------ exposicao por zona (irradiancia media nas superficies)
def media_zona():
    ac = {}; rs = np.random.default_rng(3); fonte = lambda md, a: next((f for f in (f"{BK}/limpo/{md}_{a}.npy", f"{BK}/{md}_{a}.npy") if os.path.exists(f)), None); at = {} if SEM else {(md, a): np.load(fonte(md, a), mmap_mode="r") for md in MODOS for a in ATS if fonte(md, a)}
    for m in D["malhas"]:
        if m["tipo"] != "L": continue
        P, T, U = m["P"], m["T"], m["UV1"]; t = P[T]; a = np.linalg.norm(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]), axis=1)/2; n = max(60, int(a.sum()*40)); i = rs.choice(len(T), n, p=a/a.sum()); w = rs.random((n, 2)); k = w.sum(1) > 1; w[k] = 1-w[k]; w = np.column_stack([1-w.sum(1), w])
        c = (U[T[i]]*w[..., None]).sum(1); y = (t[i]*w[..., None]).sum(1)[:, 1]; alb = np.mean(hexl(MAT[m["mat"]]["cor"])) if m["mat"] in MAT else .5; peso = a.sum()/n*(.35+alb); alvo = [(m["zona"], np.ones(n, bool))] if m["zona"] not in ("ext", None) else [("ext_f", (y < YM) & (y > CY0-3)), ("ext_t", (y >= YM) & (y < CY1))]
        for md in MODOS:
            if (md, m["atlas"]) not in at: continue
            L = at[(md, m["atlas"])].shape[0]; ix = np.clip((c*L).astype(int), 0, L-1); e = np.asarray(at[(md, m["atlas"])][ix[:, 1], ix[:, 0], :3]).astype(np.float32).mean(1)
            for z, q in alvo: s = ac.setdefault(z, {}).setdefault(md, [0., 0.]); s[0] += float((e*q).sum())*peso; s[1] += float(q.sum())*peso
    out = {z: {md: round(float(s[0]/max(s[1], 1e-6)), 4) for md, s in v.items()} for z, v in ac.items()}
    for z in ("ext_f", "ext_t"): out.setdefault(z, dict(dia=1.2, tarde=.5, art=.02))
    return out
EXPO = media_zona(); print({k: v for k, v in EXPO.items()})

# ------------------------------------------------------------------ circulacao: superficies (retangulo + z nos 4 cantos) e obstaculos
S, O = [], []
def anda(g, zf, curvo=False):
    """piso onde se anda: zf constante ou funcao(x, y)"""
    f = zf if callable(zf) else (lambda x, y: zf)
    for x0, y0, x1, y1 in decompoe(g):
        if min(x1-x0, y1-y0) < .012: continue
        nx, ny = (max(1, int((x1-x0)/2)), max(1, int((y1-y0)/2))) if curvo else (1, 1); A, B = np.linspace(x0, x1, nx+1), np.linspace(y0, y1, ny+1)
        for a, c in zip(A[:-1], A[1:]):
            for b, d in zip(B[:-1], B[1:]): S.append(r3([a, b, c, d, f(a, b), f(c, b), f(c, d), f(a, d)]))
for p in PAV:
    fora = [a for a in p.ambs if abs(a.z-p.piso) > .001]; anda(p.contorno.difference(unary_union([a.poly for a in fora])) if fora else p.contorno, p.piso)
    for a in fora: anda(a.chao, a.z)
for E in ESCADAS:
    for l in E["lances"]:
        u = np.array(l["u"]); n = np.array([-u[1], u[0]])*l["larg"]/2; p0 = np.array(l["p"])-u*l["pisada"]; p1 = np.array(l["p"])+u*(l["comp"]+.03); z0 = l["z"]; k = E["e"]/l["pisada"]; g = Polygon([p0-n, p1-n, p1+n, p0+n]); anda(g, lambda x, y: z0+min(max(((np.array([x, y])-p0) @ u)*k, 0), l["n"]*E["e"]))
    for g, z in E["patamares"]: anda(g, z)
LIS = lambda q, f: any(abs(float(f((a+c)/2, (b+d)/2))-np.mean([f(a, b), f(c, b), f(c, d), f(a, d)])) > .03 for a, b, c, d in [q.bounds])
if not K.APTO:
    for q in X.REGIOES:
        if q["tipo"] != "agua": anda(q["g"], lambda x, y, f=q["z"]: float(f(x, y)), LIS(q["g"], q["z"]))
    if X.URB:
        a, b, y0, y1 = CX0-14, CX1+14, X.YF-X.CAL, X.YF
        anda(box(a, y0, b, y1), lambda x, y: X.solo(x, min(y, y1-.01)), True); anda(box(a, y0-X.RUA, b, y0), lambda x, y: X.rua(x)+.02, True); anda(box(a, y0-X.RUA-X.CAL, b, y0-X.RUA), lambda x, y: X.rua(x)+.15, True)
for c in D["colisores"]: O.append(r3(c[:6])+([1] if len(c) > 6 else []))
PASSAVEL = ("porta", "vao", "correr", "portao")
for p in PAV:
    ab = [v.planta.buffer(.02, join_style=2) for v in p.vaos if v.tipo in PASSAVEL and v.q.get("peitoril", 0) < .3]
    for g, z1 in [(p.alv.difference(unary_union(ab)) if ab else p.alv, p.teto)]+[(m, p.piso+w["alt"]) for m, w in p.muretas]:
        for q in decompoe(g): O.append(r3([q[0], q[1], p.piso-.05, q[2], q[3], z1]))
for w in X.PISCINAS:
    for q in decompoe(w["g"].buffer(-.10, join_style=2)): O.append(r3([q[0], q[1], w["z"]-2, q[2], q[3], w["z"]+1]))

# ------------------------------------------------------------------ ambientes, vistas e sondas
VIS_ = {v["id"]: v for v in PROJ("vistas.json").get("vistas", [])}; AP = PROJ("apresentacao.json"); TX = AP.get("ambientes", {})
def curto(a):
    if "curto" in a.q: return a.q["curto"]
    n = a.nome.split(" (")[0]; return n if len(n) <= 12 else n.split()[0]
def vista(v, z): d = np.array(v["alvo"][:2])-np.array(v["pos"][:2]); d = d/max(np.linalg.norm(d), 1e-6)*3; return r3([v["pos"][0], v["pos"][1], z+1.6, v["pos"][0]+d[0], v["pos"][1]+d[1], z+1.6-.30])
MOV = []            # moveis altos, para nao por sonda dentro deles
from moveis import pegada, resolve
for q in DEC.get("moveis", []):
    i = resolve(q)
    if i["a"] is not None and not i["teto"] and i["H"] > 1.0: MOV.append((i["a"].id, pegada(i)))
A_, SON = [], {}
for a in AMB.values():
    d = dict(id=a.id, nome=a.nome, curto=curto(a), andar=a.pav.id, rects=[r3(q) for q in RECT[a.id]], area=round(float(a.q.get("area_projeto", a.area)), 2), z=a.z, forro=a.forro, desc=TX.get(a.id, {}).get("desc") if isinstance(TX.get(a.id), dict) else TX.get(a.id))
    if a.externo: d["externo"] = 1
    if a.id in VIS_: d["vista"] = vista(VIS_[a.id], a.z)
    A_.append(d); g = a.chao.difference(unary_union([m.buffer(.05) for i, m in MOV if i == a.id])) if any(i == a.id for i, _ in MOV) else a.chao; g = g if polys(g) else a.poly; c = shapely.maximum_inscribed_circle(max(polys(g), key=lambda q: q.area), tolerance=.05).coords[0]; x0, y0, x1, y1 = a.poly.bounds
    SON[a.id] = dict(c=r3([c[0], c[1], a.z+1.4]), b=r3([x0, y0, a.z, x1, y1, a.forro]))
ze = lambda x, y: X.solo(x, y) if not K.APTO else PAV[-1].topo
SON["ext_f"] = dict(c=r3([(hx0+hx1)/2, (hy0+CY0)/2, ze((hx0+hx1)/2, (hy0+CY0)/2)+1.7]), b=None); SON["ext_t"] = dict(c=r3([(hx0+hx1)/2, (hy1+CY1)/2, ze((hx0+hx1)/2, (hy1+CY1)/2)+1.7]), b=None); SON["ext_l"] = dict(c=r3([*K.MEIO, PAV[-1].topo+4]), b=None)
if not K.APTO:              # lugares externos visitaveis a pe
    e = next((v for v in VAOS if v.entrada and v.fora), None); TE = TX.get("ext", {}) if isinstance(TX.get("ext"), dict) else {}
    def lugar(i, nome, x, y, ax, ay, rot=None):
        q = VIS_.get(i); z = X.solo(x, y) if not q else X.solo(*q["pos"][:2]); A_.append(dict(id=i, nome=nome, curto=nome.split()[0], andar="ext", rects=[], area=None, z=round(z, 3), desc=TE.get(i), externo=1, pos=r3([*(rot or (x, y)), z+.6]), vista=vista(q, z) if q and q.get("a_pe") else r3([x, y, z+1.6, ax, ay, z+1.35])))
    if e: n = e.n*e.fora; dist = min(4.2, max(1.8, abs(e.c[1]-CY0)-1.0)) if abs(n[1]) > .7 else 1.8; q = e.c+n*(e.esp/2+dist); lugar("entrada", "Chegada", float(q[0]), float(q[1]), float(e.c[0]), float(e.c[1]))
    if X.PISCINAS:
        w = X.PISCINAS[0]; b = w["g"].bounds; piso = unary_union([q["g"] for q in X.REGIOES if q["tipo"] in ("piso", "deck", "jardim")]); cs = [(b[2]+1.0, b[3]+.8), (b[0]-1.0, b[3]+.8), (b[2]+1.0, b[1]-.8), (b[2]+.9, (b[1]+b[3])/2), ((b[0]+b[2])/2, b[3]+.9), (b[0]-.9, (b[1]+b[3])/2)]; livre = piso.buffer(-.28); cs = [c for c in cs if livre.contains(Point(c))] or [livre.representative_point().coords[0]]
        c = max(cs, key=lambda c: Point(c).distance(K.CHAO)); lugar("piscina", w["q"].get("nome", "Piscina"), *map(float, c), *map(float, ((w["g"].centroid.x+K.CHAO.centroid.x)/2, hy1 if c[1] > hy1 else (hy0+hy1)/2)), rot=w["g"].centroid.coords[0])
    elif CY1-hy1 > 3: c = ((hx0+hx1)/2+1.5, CY1-1.2); lugar("fundos", "Jardim dos fundos", *c, (hx0+hx1)/2, hy1)
    for q in CASA.get("lugares", []): lugar(q["id"], q["nome"], *q["em"], *q["olha"])

# ------------------------------------------------------------------ ambientes integrados (mesma exposicao)
pai = {a.id: a.id for a in AMB.values()}
def raiz(k):
    while pai[k] != k: k = pai[k]
    return k
L_ = [a for a in AMB.values() if not a.externo]
for i, a in enumerate(L_):
    for b in L_[i+1:]:
        if a.pav is not b.pav: continue
        aberto = a.poly.buffer(.02).intersection(b.poly.buffer(.02)).area/.04 if a.poly.distance(b.poly) < .03 else 0
        if aberto > 1.2 or any(v.tipo == "vao" and v.larg >= 1.5 and {v.lado[1], v.lado[-1]} == {a, b} for v in a.pav.vaos): pai[raiz(a.id)] = raiz(b.id)
GR = {}
for k in pai: GR.setdefault(raiz(k), []).append(k)

# ------------------------------------------------------------------ planta (vetores para o mapa interativo)
PLA = {}
for p in PAV:
    par = p.alv.difference(unary_union([v.planta for v in p.vaos])) if p.vaos else p.alv; g = unary_union([p.cheio]); folhas = []; vaos = []
    for v in p.vaos:
        a, b = v.c-v.u*v.larg/2, v.c+v.u*v.larg/2; vaos.append(dict(t="V" if v.tipo == "vao" else "P" if v.tipo in ("porta", "portao") else "J", s=r3([*a, *b])))
        if v.tipo == "porta":
            from arquitetura import abertura
            hu, sn = abertura(v); h = v.c+v.u*hu*v.larg/2; folhas.append(dict(h=r3(h), a=r3(v.n*sn), f=r3(-v.u*hu), l=v.larg))
    deg = []
    for E in ESCADAS:
        if E["a"] is p or E["b"] is p:
            for l in E["lances"]:
                u = np.array(l["u"]); n = np.array([-u[1], u[0]])*l["larg"]/2; deg += [r3([*(np.array(l["p"])+u*l["pisada"]*j-n), *(np.array(l["p"])+u*l["pisada"]*j+n)]) for j in range(l["n"])]
    ext = []
    if not K.APTO:
        nivel = lambda z: min(PAV, key=lambda q: abs(q.piso-z)); base = K.PORID.get(CASA.get("pav_externo"))
        for q in X.REGIOES:
            c = q["g"].representative_point(); z = float(q["z"](c.x, c.y))
            if (base or nivel(z)) is not p: continue
            cl = "agua" if q["tipo"] == "agua" else "verde" if q["mat"] in ("grama", "terra", "seixo") else "deck" if str(q["mat"]).startswith("deck") else "piso"
            for w in polys(shapely.simplify(q["g"], .02)): ext.append(dict(c=cl, p=[r3(t) for t in w.exterior.coords[:-1]], **({"ir": "piscina"} if cl == "agua" else {})))
        if ext: g = unary_union([g, box(max(CX0, hx0-6), max(CY0, hy0-7), min(CX1, hx1+6), min(CY1, hy1+9))])
    b = g.bounds; PLA[p.id] = dict(paredes=[[[r3(c) for c in an.coords[:-1]] for an in (q.exterior, *q.interiors)] for q in polys(shapely.simplify(par, .001))], vaos=vaos, folhas=folhas, degraus=deg, ext=ext, caixa=r3([b[0]-.35, b[1]-.35, b[2]+.35, b[3]+.35]))

# ------------------------------------------------------------------ entorno: relevo para a camera nao entrar no chao e borda para o horizonte
LX0, LY0, LX1, LY1 = X.LIM if not K.APTO else (CX0-94, CY0-90, CX1+94, CY1+100)
cota = (lambda x, y: X.solo(x, y)) if not K.APTO else (lambda x, y: float(K.TERRENO(*K.MEIO))); nx, ny = 40, 40; gx, gy = np.linspace(LX0, LX1, nx), np.linspace(LY0, LY1, ny); SOLO = dict(x=[round(float(gx[0]), 2), round(float(gx[-1]), 2)], y=[round(float(gy[0]), 2), round(float(gy[-1]), 2)], n=[nx, ny], z=[round(cota(x, y), 2) for y in gy for x in gx])
borda = []
for i in range(128):
    t = i/32; s = int(t); f = t-s; x, y = (LX0+(LX1-LX0)*f, LY0) if s == 0 else (LX1, LY0+(LY1-LY0)*f) if s == 1 else (LX1-(LX1-LX0)*f, LY1) if s == 2 else (LX0, LY1-(LY1-LY0)*f); borda.append(round(cota(x, y), 2))
HOR = dict(lim=r3([LX0, LY0, LX1, LY1]), borda=borda, rua=r3([X.YF-X.CAL-X.RUA/2, X.RUA/2+.6]) if X.URB else None, cor=hexl(MAT[K.ENT.get("mat", "campo") if K.ENT["tipo"] != "cidade" else "concreto"]["cor"]), arvores=K.ENT["tipo"] not in ("nenhum",) and bool(D["prototipos"]))

# ------------------------------------------------------------------ tour: apresentacao.tour -> trajetos de camera
def tour():
    out = []; A = {a["id"]: a for a in A_}; cid = lambda q: "fora" in q and VIS_.get(q["fora"])
    for q in AP.get("tour", []):
        b = dict(voz=q["id"], h=q.get("hora", "dia"), t=q.get("titulo", ""), d=q.get("texto", ""), s=q.get("s", 6.5))
        if "p" in q: out.append({**b, "p": q["p"], "a": q["a"], **({"zona": q["zona"], "int": 1} if q.get("zona") else {})}); continue
        if "fora" in q:
            v = VIS_.get(q["fora"])
            if not v: print("tour: vista externa inexistente", q["fora"]); continue
            c, t = np.array(v["pos"], float), np.array(v["alvo"], float); w = c-t; f = q.get("giro", 9)/2; rot = lambda g: t+np.array([w[0]*math.cos(g)-w[1]*math.sin(g), w[0]*math.sin(g)+w[1]*math.cos(g), w[2]]); g = math.radians(f)*(1 if q.get("sentido", "+") == "+" else -1); out.append({**b, "p": [r3(rot(-g)), r3(t+(rot(g)-t)*.95)], "a": [r3(t), r3(t)], "fora": 1}); continue
        a = A.get(q["amb"])
        if not a or not a.get("vista"): print("tour: ambiente sem vista", q["amb"]); continue
        v = np.array(a["vista"]); d = v[3:5]-v[:2]; d /= np.linalg.norm(d); l, f = (.10, .16) if (a["area"] or 99) < 7 else (.24, .42); n = np.array([d[1], -d[0]]); rects = a["rects"]; poly = AMB[a["id"]].poly.buffer(-.25) if a["id"] in AMB else None
        p0, p1 = v[:2]+n*l, v[:2]-n*l+d*f
        if poly is not None and polys(poly): p0, p1 = [np.array(w) if poly.contains(Point(w)) or not poly.contains(Point(v[:2])) else np.array(shapely.ops.nearest_points(poly, Point(w))[0].coords[0]) for w in (p0, p1)]
        out.append({**b, "id": a["id"], "int": 1, "zona": a["id"] if a["id"] in AMB else ("ext_f" if v[1] < YM else "ext_t"), "p": [r3([*p0, v[2]-.08]), r3([*p1, v[2]-.08])], "a": [r3(v[3:]), r3([v[3]+d[0]*.4, v[4]+d[1]*.4, v[5]])]})
    return out

# ------------------------------------------------------------------ materiais e metadados
MT = {}
for k in sorted(usados):
    if k.startswith("ph:"):
        d = PH[k]; n = "ph_"+k.split(":")[2]; f = d["fator"]; t = dict(cor=[1, 1, 1] if d["d"] or not f else r3(f[:3]), rug=d["rug"], met=d["met"], fn=1)
        if d["d"]: t["tex"] = n+"_d"
        if d["n"]: t["nor"] = n+"_n"
        if d["arm"]: t["arm"] = n+"_a"
        if d["alfa"] != "OPAQUE": t["alfa"] = 1
        t["duplo"] = 1; t["src"] = {x: d[x] for x in ("d", "n", "arm") if d[x]}
    else:
        if k not in MAT: sys.exit(f"material sem definicao em materiais.json: {k}")
        d = MAT[k]; t = dict(cor=[1, 1, 1] if d.get("tex") else hexl(d["cor"]), media=hexl(d["cor"]), rug=d.get("rug", .7), met=d.get("met", 0))
        if d.get("tex") and d.get("mul"): t["cor"] = [round(a/max(b, 1e-4), 4) for a, b in zip(t["media"], hexl(MAT[d["mul"]]["cor"]))]   # mesma textura de outro material, com outra tinta
        for x in ("tex", "nor", "fn", "emi"):
            if x in d: t[x] = d[x]
        for x in ("alfa", "duplo", "folha"):
            if d.get(x): t[x] = 1
        if "fino" in d: t["fino"] = d["fino"]
    MT[k] = t
vf = os.path.join(SA, "visao.json"); VIS = json.load(open(vf)) if os.path.exists(vf) else None      # o que cada ambiente enxerga (visivel.py)
if VIS and VIS["chave"] != [len(malhas), sum(m["nv"] for m in malhas), sum(m["nt"] for m in malhas)]: print("aviso: visao.json e de outra geometria; rode visivel.py e exporte de novo"); VIS = None
if VIS and len(VIS["zonas"]) > 28: print(f"aviso: {len(VIS['zonas'])} zonas; acima de 28 o visor desenha tudo sempre (mais pesado). Junte ambientes pequenos se o celular engasgar"); VIS = None
if VIS and len(VIS["zonas"]) > 27: VIS = None                                                      # o navegador tem 32 camadas de visibilidade
f2 = lambda v: f"{v:,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".")
total = sum(p.contorno.difference(unary_union([a.poly for a in p.ambs if a.externo and a.q.get("coberto") is False] or [Polygon()])).area for p in PAV)
ficha = AP.get("ficha") or ([["Terreno", f2(K.LOTE.area)+" m²"]] if K.LOTE is not None else [])+[["Área medida no modelo", f2(total)+" m²"]]+[[p.nome, f2(p.contorno.area)+" m²"] for p in PAV]
cred = ["Plantas, objetos, texturas e céus: Poly Haven (CC0)."]+(["Automóvel: adaptação de “Car Concept”, © Khronos Group e Darmstadt Graphics Group (CC BY 4.0)."] if any(k.startswith("pintura") for k in usados) else [])
nome = AP.get("nome", CASA.get("nome", "Residência")); APR = dict(nome=nome, sobre=AP.get("sobre", "Visita 3D interativa"), resumo=AP.get("resumo", f"{f2(total)} m² em {len(PAV)} pavimento{'s' if len(PAV) > 1 else ''}."), texto=AP.get("texto", ""), meta=AP.get("meta", f"Visita 3D interativa: {nome}, direto no navegador."), ficha=ficha, nota=AP.get("nota", "Paredes, níveis, aberturas, escadas e cobertura seguem o projeto arquitetônico. Acabamentos, mobiliário, iluminação e paisagismo são uma proposta de ambientação. O entorno é ilustrativo."), creditos=cred, url=AP.get("url", ""), arquivo=AP.get("arquivo", "visita-3d"))
e = next((v for v in VAOS if v.entrada), None); from sugere import tipo
ini = next((a.id for t in ("sala", "jantar", "cozinha") for a in sorted(AMB.values(), key=lambda a: not e or a.pav is not e.pav) if tipo(a) == t and a.id in VIS_), next((a["id"] for a in A_ if a.get("vista")), None)); alt = max(float(m["P"][:, 2].max()) for m in D["malhas"] if m["camada"] in ("cob", PAV[-1].id))
json.dump(dict(malhas=malhas, materiais=MT, ambientes=A_, sondas=SON, superficies=S, obstaculos=O, instancias=[dict(p=n, pos=r3(q), e=round(e_, 3)) for n, q, e_ in D["instancias"]], planta=PLA, expo=EXPO, pavs=[dict(id=p.id, nome=p.nome, z=p.piso, teto=p.teto, topo=p.topo, caixa=r3(p.cheio.bounds)) for p in PAV],
    terreo=(e.pav if e else PAV[0]).id, inicio=ini, externas=["ext_f", "ext_t", "ext_l", *sorted(EXTERNO)], cobertas=sorted(COBERTA), grupos=[g for g in GR.values() if len(g) > 1], ymeio=round(YM, 2), casa=r3([hx0, hy0, PAV[0].piso, hx1, hy1, alt]), lote=r3([CX0, CY0, CX1, CY1]), solo=SOLO, horizonte=HOR, muro=any(m["camada"] == "muro" for m in malhas), apto=K.APTO,
    agua=round(X.PISCINAS[0]["z"]-.05, 3) if X.PISCINAS else -99, portas={k: {**v, **{q: r3(v[q]) for q in ("h", "c", "u", "d") if q in v}} for k, v in D["portas"].items()}, visao=VIS and dict(zonas=VIS["zonas"], ve=VIS["ve"]), vizinhas=[r3([a, b, c, d, z+X.ALT_VIZ]) for a, b, c, d, z, _ in X.VIZINHAS], sol={k: dict(az=v["az"], el=v["el"]) for k, v in D["sol"].items()}, apres=APR, tour=tour()), open(f"{BR}/cena.json", "w"), ensure_ascii=False)
os.makedirs(os.path.join(WEB, "src"), exist_ok=True); json.dump(APR, open(os.path.join(WEB, "src", "apresentacao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
open(f"{BR}/malhas.bin", "wb").write(b"".join(buf)); print(len(malhas), "malhas", sum(m["nv"] for m in malhas), "vert", sum(m["nt"] for m in malhas), "tri", f"{pos/1e6:.1f} MB;", len(O), "obstaculos", len(S), "superficies;", len({m['zona'] for m in malhas}), "zonas")
