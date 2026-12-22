"""Arquitetura a partir de projeto/casa.json: alvenaria, lajes, forros, esquadrias, escadas, guarda-corpos e coberturas, em qualquer angulo.
Cada pavimento e uma camada; o que fica acima do corte (e o forro) pertence a camada de cima, para o modelo poder ser visto "sem telhado"."""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

import casa as K
from casa import AMB, PAV, VAOS, CASA, DEC, LAJE, acab, camada_cima, intervalos, polys
from geo import Cena, Solido, caixa, cilindro, cx, disco, junta, quadri, reta, tubo

GRANDE = 1e3
faixa = lambda s0, z0, s1, z1: box(s0, z0, s1, z1)

# ------------------------------------------------------------------ atlas de luz: ambientes internos repartidos em A0 e A1, por area de superficie
ATLAS, _s = {}, [0.0, 0.0]
for a in sorted((a for a in AMB.values() if not a.externo), key=lambda a: -a.area):
    k = 0 if _s[0] <= _s[1] else 1; ATLAS[a.id] = f"A{k}"; _s[k] += 2*a.area+a.poly.length*(a.forro-a.z)
atlas = lambda zona: ATLAS.get(zona, "A2")

LADOS = {"+x": (-1, 0), "-x": (1, 0), "+y": (0, -1), "-y": (0, 1)}      # lado do ambiente em que a parede esta -> normal dela (para dentro do ambiente)
def mat_parede(a, n, d):
    """[(poligono-limite em (s, z), material)] da parede; o primeiro que cobre vence"""
    out = []
    for q in DEC.get("paredes_destaque", []):
        if q["amb"] != a.id: continue
        l = q.get("lado"); m = LADOS[l] if isinstance(l, str) else (-math.cos(math.radians(l)), -math.sin(math.radians(l))) if l is not None else n
        if m[0]*n[0]+m[1]*n[1] < .95: continue
        s0, s1 = sorted((q.get("de", -GRANDE), q.get("ate", GRANDE)))
        if n[1] > .5 or n[0] < -.5: s0, s1 = -s1, -s0        # de/ate sao dados na coordenada x (ou y) do desenho
        out.append((faixa(s0, a.z+q.get("z0", -9), s1, a.z+q.get("z1", 99)), q["mat"]))
    return out+[(faixa(-GRANDE, -GRANDE, GRANDE, GRANDE), acab("parede", a, "branco_int" if a.externo else "parede"))]

def mat_fachada(n, d, p):
    """acabamentos.fachada: material unico ou {"padrao": m, "trechos": [{"pav"?, "lado"?: "frente|fundos|esquerda|direita", "de"?, "ate"?, "z0"?, "z1"?, "mat"}]}"""
    f = DEC.get("acabamentos", {}).get("fachada", "branco"); f = {"padrao": f} if isinstance(f, str) else f; out = []
    N = {"frente": (0, -1), "fundos": (0, 1), "esquerda": (-1, 0), "direita": (1, 0)}
    for q in f.get("trechos", []):
        if q.get("pav") and (p is None or q["pav"] != p.id): continue
        if "lado" in q and N[q["lado"]][0]*n[0]+N[q["lado"]][1]*n[1] < .8: continue
        if "plano" in q and abs(q["plano"]-(d*(n[0] or n[1]))) > .05: continue
        s0, s1 = sorted((q.get("de", -GRANDE), q.get("ate", GRANDE)))
        if n[1] > .5 or n[0] < -.5: s0, s1 = -s1, -s0
        out.append((faixa(s0, q.get("z0", -GRANDE), s1, q.get("z1", GRANDE)), q["mat"]))
    return out+[(faixa(-GRANDE, -GRANDE, GRANDE, GRANDE), f.get("padrao", "branco"))]

def pinta(C, n, d, g, regras, zona, camada, **k):
    for lim, m in regras:
        q = g.intersection(lim)
        if polys(q): C.plano(n, d, q, m, zona, camada, **k); g = g.difference(lim)

def solo_em(n, d, s0, s1, off=.06):
    """linha do solo encostada ao plano: [(s, z)]"""
    from externos import solo
    t = np.array([-n[1], n[0]]); o = np.array(n)*(d+off); S = np.linspace(s0, s1, max(2, int((s1-s0)/.5)+2)); return [(s, solo(*(o+t*s))) for s in S]

def faces_verticais(C, V, camada):
    for (nx, ny, d), rem in V:
        n = (nx, ny)
        # faces internas dos vaos
        req = [faixa(a-.001, v.z0-.001, b+.001, v.z1+.001) for v in VAOS if abs(nx*v.u[0]+ny*v.u[1]) > .7 for a, b in intervalos(n, d, .02, v.planta)]
        if req:
            req = unary_union(req); r = rem.intersection(req)
            if polys(r): C.plano(n, d, r, acab("requadro", None, "requadro"), "ext", camada, atlas="A2", dens=.7); rem = rem.difference(req)
        for p in PAV:
            z0, z1 = (p.piso-(9 if p.i == 0 else .0), p.topo)
            if not polys(rem.intersection(faixa(-GRANDE, z0, GRANDE, z1))): continue
            baixo = [a for a in PAV[p.i-1].ambs if a.duplo] if p.i else []; cima = PAV[p.i+1] if p.i+1 < len(PAV) else None
            for a in p.ambs+baixo:
                for s0, s1 in _une(intervalos(n, d, .03, a.poly)+intervalos(n, d, .004, a.poly)):
                    pc = rem.intersection(faixa(s0, z0, s1, z1))
                    if not polys(pc): continue
                    rem = rem.difference(faixa(s0, z0, s1, z1)); chao = (a.z if a.pav is p else z0)-.001
                    teto = a.forro if a.pav is not p or not a.duplo else p.teto; lim = [faixa(s0, chao, s1, teto)]
                    if cima is not None and not cima.vazio.is_empty: lim += [faixa(max(u, s0), chao, min(v, s1), z1) for u, v in intervalos(n, d, .03, cima.vazio) if min(v, s1) > max(u, s0)]   # espelho da laje no vao da escada
                    vis = pc.intersection(unary_union(lim)); pinta(C, n, d, vis, mat_parede(a, n, d), a.id, camada, atlas=atlas(a.id))
                    if a.pav is p and not a.externo and not a.q.get("molhado") and a.q.get("rodape", True): rodape(C, vis, n, d, a, camada)
        if polys(rem):
            b = rem.bounds; L = solo_em(n, d, b[0], b[2])      # nao gasta luz no que esta enterrado
            if b[1] < max(z for _, z in L)+.1: rem = rem.difference(Polygon([(b[0]-.01, -GRANDE), *[(s, z-.08) for s, z in L], (b[2]+.01, -GRANDE)]).buffer(0))
            for p in PAV:
                q = rem.intersection(faixa(-GRANDE, -GRANDE if p.i == 0 else p.piso, GRANDE, p.topo if p.i+1 < len(PAV) else GRANDE))
                if polys(q): pinta(C, n, d, q, mat_fachada(n, d, p), "ext", camada, atlas="A2")

def _une(iv):
    out = []
    for a, b in sorted(iv):
        if out and a <= out[-1][1]+1e-3: out[-1][1] = max(out[-1][1], b)
        else: out.append([a, b])
    return out

def rodape(C, vis, n, d, a, camada, alt=.12, esp=.014):
    mt = acab("rodape", a, "rodape")
    if mt == "nenhum": return
    for q in polys(vis.intersection(faixa(-GRANDE, a.z-.01, GRANDE, a.z+.02))):
        s0, _, s1, _ = q.bounds; k = dict(atlas=atlas(a.id), dens=.6); C.plano(n, d+esp, faixa(s0, a.z, s1, a.z+alt), mt, a.id, camada, **k)
        t = np.array([-n[1], n[0]]); o = np.array(n); P = [o*d+t*s0, o*(d+esp)+t*s0, o*(d+esp)+t*s1, o*d+t*s1]; C.hor(shapely.geometry.polygon.orient(Polygon(P)), a.z+alt, True, mt, a.id, camada, **k)

def tabica(C, g, z, zona, camada, par):
    """junta de sombra entre forro e parede"""
    ms = []
    for p in polys(g):
        co = list(shapely.geometry.polygon.orient(p, 1).exterior.coords)
        for (xa, ya), (xb, yb) in zip(co[:-1], co[1:]):
            L = math.hypot(xb-xa, yb-ya)
            if L < .3: continue
            nx, ny = -(yb-ya)/L, (xb-xa)/L; m = ((xa+xb)/2-nx*.05, (ya+yb)/2-ny*.05)
            if not par.buffer(.01).contains(shapely.geometry.Point(m)): continue
            q = lambda x, y, h: (x+nx*.0015, y+ny*.0015, h); ms.append(quadri(q(xb, yb, z-.016), q(xa, ya, z-.016), q(xa, ya, z), q(xb, yb, z), sub=.5))
    if ms: C.add(junta(ms), "tabica", zona, camada)

# =============================================================================== alvenaria, lajes e forros
def abre(S, vaos):
    for v in vaos: S.sub(v.planta, v.z0, v.z1)

def _alv(S, p, z0, z1):
    for g, w in p.paredes: S.add(g, max(z0, p.piso+w.get("base", 0)), z1)

def estrutura(C):
    from externos import solo
    for p in PAV:
        S = Solido(); b = PAV[p.i-1] if p.i else None; fundo = None
        if b is None:
            zs = [solo(x, y) for x, y in np.array(p.cheio.simplify(.2).exterior.coords)[:, :2]] if len(polys(p.cheio)) == 1 else [p.piso]; fundo = p.piso-.30 if K.APTO else min(min(zs), p.piso)-.35; S.add(p.contorno, fundo, p.piso)
        else:
            S.add(p.contorno.intersection(b.cheio), b.teto, p.piso); sobra = p.contorno.difference(b.cheio.buffer(.001))
            for g in polys(sobra):          # fora da projecao de baixo: apoiado no terreno (aterro) ou em balanco
                c = g.representative_point(); zt = solo(c.x, c.y); S.add(g.buffer(.002, join_style=2), zt-.35 if zt > p.piso-1.3 else p.piso-.15, p.piso)
            desc = unary_union([a.poly for a in b.ambs if a.q.get("coberto") is False]); laje = b.cheio.difference(p.cheio).difference(desc.buffer(.01, join_style=2)).buffer(-.02, join_style=2).buffer(.02, join_style=2)
            for g in polys(laje): S.add(g, b.teto, b.teto+LAJE)
            _alv(S, b, b.corte, b.teto); abre(S, b.vaos)
        if not p.vazio.is_empty: S.sub(p.vazio, (b.teto if b else p.piso)-.01, p.piso+.001)
        for a in p.ambs:
            if a.z < p.piso-.001: S.sub(a.poly, a.z, p.piso)
            elif a.z > p.piso+.001: S.add(a.poly, p.piso, a.z)
        _alv(S, p, p.piso, p.corte)
        for g, w in p.muretas: S.add(g, p.piso, p.piso+w["alt"])
        abre(S, p.vaos); V, H = S.faces(); faces_verticais(C, V, p.id); vp = unary_union([v.planta for v in p.vaos]) if p.vaos else Polygon()
        for (z, s), g in H:
            if s > 0:
                g = piso(C, g, z, p)
                if abs(z-p.corte) < .001: C.hor(g, z, True, "corte", "ext", p.id, atlas="X")
                elif z > p.piso+.02: C.hor(g, z, True, acab("soleira", None, "soleira"), "ext", p.id, atlas="A2", dens=.7)
                elif b and abs(z-(b.teto+LAJE)) < .001 and abs(z-p.piso) > .001: C.hor(g, z, True, "laje_imper", "ext", p.id, atlas="A2", dens=.5)
                else: C.hor(g.buffer(-.0005, join_style=2).buffer(.002, join_style=2), z-.0004, True, acab("soleira", None, "soleira"), "ext", p.id, atlas="A2", dens=.7)   # entra 1,5 mm por baixo do piso: sem fresta entre os dois
            elif b and abs(z-b.corte) < .001 or (fundo is not None and z < fundo+.001): continue
            elif b and abs(z-b.teto) < .001: C.hor(g.difference(b.cheio.difference(unary_union([a.poly for a in b.ambs if a.q.get("coberto") is False]))), z, False, "branco", "ext", p.id, atlas="A2", dens=.6)
            else: C.hor(g, z, False, "requadro" if z > p.piso else "branco", "ext", p.id, atlas="A2", dens=.7)
        for w in CASA.get("pilares", []):
            if w["pav"] == p.id and w.get("raio"):
                x, y = w["em"]; r = w["raio"]; C.add(cilindro(r, p.teto-p.piso, 40, False, .25).mover(x, y, p.piso), w.get("mat", "branco"), "ext", p.id); C.colide(x-r, y-r, p.piso, x+r, y+r, p.teto)
    for a in AMB.values(): forros(C, a)

def piso(C, g, z, p):
    for a in p.ambs:
        if abs(a.z-z) > .002: continue
        q = g.intersection(a.poly)
        if polys(q): mt = acab("piso", a, "porc_externo" if a.externo else "porcelanato"); C.hor(q, z, True, mt, a.id, p.id, atlas=atlas(a.id), rot=mt.startswith(("piso_madeira", "deck"))); g = g.difference(a.poly)
    return g

def forros(C, a):
    if a.q.get("coberto") is False: return
    p = a.pav; cam = camada_cima(p); cima = PAV[p.i+1] if p.i+1 < len(PAV) else None; mt = acab("forro", a, "gesso"); furo = cima.vazio if cima else Polygon()
    partes = [(a.poly.difference(furo), p.teto if a.duplo else a.forro, cam)]
    if a.duplo and cima: partes.append((a.poly.intersection(furo), cima.teto, camada_cima(cima)))
    for g, z, c in partes:
        if not polys(g): continue
        C.hor(g, z, False, mt, a.id, c, atlas=atlas(a.id), dens=.75)
        if not a.externo: tabica(C, g, z, a.id, c, p.alv)

# =============================================================================== cobertura
def laje_final(C):
    """camada 'cob': alto das paredes do ultimo pavimento, laje, platibanda e pe-direitos maiores"""
    p = PAV[-1]; S = Solido(); _alv(S, p, p.corte, p.teto); desc = [a.poly for a in p.ambs if a.q.get("coberto") is False]; alto = {a.id: a.poly.buffer(.15, join_style=2) for a in K.ELEVADOS}; base = p.cheio.difference(unary_union(desc).buffer(.01, join_style=2)).buffer(-.02, join_style=2).buffer(.02, join_style=2) if desc else p.cheio
    if alto: base = base.difference(unary_union([a.poly for a in K.ELEVADOS]))
    S.add(base, p.teto, p.topo)
    for a in K.ELEVADOS:
        g = alto[a.id]; S.add(g.difference(a.poly), p.corte, a.forro); S.add(g, a.forro, a.forro+LAJE); topos = a.forro+LAJE
        if a.q.get("platibanda", .3): S.add(g.difference(g.buffer(-.15, join_style=2)), topos, topos+a.q.get("platibanda", .3))
    for c in CASA.get("coberturas", [{"tipo": "plana"}]):
        if c.get("tipo", "plana") == "plana" and c.get("platibanda", .5): g = K.forma(c) if any(k in c for k in ("ret", "poligono")) else base; S.add(g.difference(g.buffer(-.15, join_style=2)), p.topo, p.topo+c.get("platibanda", .5))
    abre(S, p.vaos); V, H = S.faces(); faces_verticais(C, V, "cob"); inclin = unary_union([K.forma(c) for c in CASA.get("coberturas", []) if c.get("tipo", "plana") != "plana"]) if CASA.get("coberturas") else Polygon()
    for (z, s), g in H:
        if s > 0: g = g.difference(inclin) if abs(z-p.topo) < .001 else g; C.hor(g, z, True, "laje_imper" if any(abs(z-q) < .001 for q in [p.topo]+[a.forro+LAJE for a in K.ELEVADOS]) else "rufo", "ext", "cob", atlas="A2", dens=.5)
        elif abs(z-p.corte) > .001:
            if abs(z-p.teto) < .001 or any(abs(z-a.forro) < .001 for a in K.ELEVADOS): g = g.difference(p.cheio)
            C.hor(g, z, False, "branco" if z > p.teto-.01 else "requadro", "ext", "cob", atlas="A2", dens=.7)

def telhado(C, c, camada="cob"):
    """uma, duas ou quatro aguas sobre um contorno convexo (telhados em L: some dois). O contorno ja inclui o beiral."""
    g = shapely.geometry.polygon.orient(K.forma(c, "da cobertura"), 1); P = np.array(g.exterior.coords)[:-1]; z0 = c.get("base", PAV[-1].topo); i = c.get("inclinacao", 30)/100; mt = c.get("mat", "telha_ceramica"); esp = c.get("esp", .12); tp = c["tipo"]
    pl = []                                              # planos z = z0 + i*(distancia a borda), pela normal para dentro
    for a, b in zip(P, np.roll(P, -1, 0)):
        L = np.linalg.norm(b-a); n = np.array([-(b-a)[1], (b-a)[0]])/L; pl.append((n, n @ a, L))
    if tp == "duas_aguas":
        q = c.get("cumeeira"); k = np.array([1, 0] if q == "x" else [0, 1] if q == "y" else (lambda n: [-n[1], n[0]])(min(pl, key=lambda t: -t[2])[0]), float); pl = [t for t in pl if abs(t[0] @ k) < .3]
    elif tp == "uma_agua":
        k = {"frente": (0, 1), "fundos": (0, -1), "esquerda": (1, 0), "direita": (-1, 0)}[c.get("cai", "fundos")]; pl = [max(pl, key=lambda t: t[0] @ np.array(k))]
    elif tp != "quatro_aguas": raise K.Erro(f"cobertura: tipo desconhecido {tp}")
    alt = lambda x, y: z0+i*max(0, min(n[0]*x+n[1]*y-d for n, d, _ in pl)); G = box(-GRANDE, -GRANDE, GRANDE, GRANDE); partes = []
    for a, (n, d, _) in enumerate(pl):
        r = g
        for b, (m, e, _) in enumerate(pl):
            if a == b: continue
            v = n-m; w = d-e                             # fica onde n.p-d <= m.p-e
            if np.linalg.norm(v) < 1e-9: continue
            v_ = v/np.linalg.norm(v); w_ = w/np.linalg.norm(v); t = np.array([-v_[1], v_[0]]); o = v_*w_; r = r.intersection(Polygon([o+t*99, o-t*99, o-t*99-v_*199, o+t*99-v_*199]))
        for q in polys(r): partes.append((q, n, d))
    from geo import Reg
    f = math.sqrt(1+i*i)
    for q, n, d in partes:
        U = np.array([n[1], -n[0], 0]); Vv = np.array([n[0], n[1], i])/f; o = np.array([n[0]*d, n[1]*d, z0]); N = np.cross(U, Vv); pts = [(np.array([x, y]) @ U[:2], (n @ np.array([x, y])-d)*f) for x, y in q.exterior.coords]
        C.regs.append(Reg(shapely.geometry.polygon.orient(Polygon(pts), 1), o, U, Vv, N, mt, "ext", camada, dens=.6, atlas="A2", uvlocal=True))
        baixo = [(-x, y) for x, y in pts]; C.regs.append(Reg(shapely.geometry.polygon.orient(Polygon(baixo), 1), o-N*esp, -U, Vv, -N, c.get("mat_beiral", "forro_madeira"), "ext", camada, dens=.4, atlas="A2", uvlocal=True))
    ms = []; co = P.tolist()+[P[0].tolist()]             # testeira
    for (xa, ya), (xb, yb) in zip(co[:-1], co[1:]):
        L = LineString([(xa, ya), (xb, yb)]); cortes = sorted({0., L.length} | {L.project(shapely.geometry.Point(v)) for q, _, _ in partes for v in q.exterior.coords if L.distance(shapely.geometry.Point(v)) < 1e-6})
        for u, v in zip(cortes[:-1], cortes[1:]):
            if v-u < .01: continue
            a, b = L.interpolate(u), L.interpolate(v); za, zb = alt(a.x, a.y), alt(b.x, b.y); ms.append(quadri((a.x, a.y, za-esp*1.06), (b.x, b.y, zb-esp*1.06), (b.x, b.y, zb), (a.x, a.y, za), sub=.8))
    C.add(junta(ms), c.get("mat_testeira", "branco"), "ext", camada)
    cum = []                                             # cumeeira e espigoes
    for a in range(len(partes)):
        for b in range(a+1, len(partes)):
            r = partes[a][0].boundary.intersection(partes[b][0].boundary.buffer(1e-4))
            for l in getattr(r, "geoms", [r]):
                if l.geom_type == "LineString" and l.length > .1: (xa, ya), (xb, yb) = l.coords[0], l.coords[-1]; cum.append(reta((xa, ya, alt(xa, ya)-.015), (xb, yb, alt(xb, yb)-.015), .07, 10, .5))
    if cum and mt.startswith("telha_cer"): C.add(junta(cum), mt, "ext", camada)
    # oitoes: fecha o vao entre o alto das paredes e o telhado
    par = K.forma(c["paredes"], "do oitao") if c.get("paredes") else PAV[-1].cheio.intersection(g)
    for q in polys(par):
        co = list(shapely.geometry.polygon.orient(shapely.simplify(q, .003), 1).exterior.coords)
        for (xa, ya), (xb, yb) in zip(co[:-1], co[1:]):
            L = math.hypot(xb-xa, yb-ya)
            if L < .05: continue
            n = ((yb-ya)/L, (xa-xb)/L); d = n[0]*xa+n[1]*ya; t = np.array([-n[1], n[0]]); S_ = np.linspace(0, L, max(3, int(L/.25)+2)); pts = [(t @ np.array([xa+(xb-xa)*s/L, ya+(yb-ya)*s/L]), alt(xa+(xb-xa)*s/L, ya+(yb-ya)*s/L)-esp*.9) for s in S_]
            if max(z for _, z in pts) < z0+.02: continue
            pinta(C, n, d, Polygon([(pts[0][0], z0-.001), (pts[-1][0], z0-.001), *[(s, max(z, z0)) for s, z in pts[::-1]]]).buffer(0), mat_fachada(n, d, None), "ext", camada, atlas="A2", dens=.7)

def coberturas(C):
    if not PAV: return
    laje_final(C)
    for c in CASA.get("coberturas", []):
        if c.get("tipo", "plana") != "plana": telhado(C, c, c.get("camada", "cob"))

# =============================================================================== esquadrias (montadas em coordenadas locais: x ao longo da parede, y para +n)
def barra(s0, z0, s1, z1, c, esp, sub=.35): return cx(s0, c-esp/2, z0, s1, c+esp/2, z1, r=.003, seg=1, sub=sub)
def vidro(C, s0, z0, s1, z1, c, mat="vidro"): C.add(quadri((s0, c, z0), (s1, c, z0), (s1, c, z1), (s0, c, z1)), mat, None, None, "G")
def folha_vidro(C, s0, z0, s1, z1, c, mat, m=.05, esp=.035, vid="vidro"):
    C.add(junta([barra(s0, z0, s1, z0+m, c, esp), barra(s0, z1-m, s1, z1, c, esp), barra(s0, z0+m, s0+m, z1-m, c, esp), barra(s1-m, z0+m, s1, z1-m, c, esp)]), mat, None, None); vidro(C, s0+m, z0+m, s1-m, z1-m, c, vid)

VIDRO = {"janela", "fixo", "basculante", "maximar", "correr", "porta_vidro"}
def esquadrias(C):
    C.portas = {}; al = acab("esquadria", None, "aluminio")
    for v in VAOS:
        if v.tipo == "vao": continue
        L = Cena(); a = v.larg/2; z0, z1 = v.z0, v.z1; q = .04; zona = v.amb.id if v.amb else "ext"; anim = None; mt = v.q.get("mat", al)
        if v.tipo in VIDRO:
            desce = v.tipo in ("correr", "porta_vidro"); qi = .015 if desce else q; vid = v.q.get("vidro", "vidro")
            L.add(junta([barra(-a, z1-q, a, z1, 0, .09), barra(-a, z0, a, z0+qi, 0, .09), barra(-a, z0, -a+q, z1, 0, .09), barra(a-q, z0, a, z1, 0, .09)]), mt, None, None); a0, a1, b0, b1 = -a+q, a-q, z0+qi, z1-q
            nf = v.q.get("folhas", (2 if v.larg < 2.6 else 4) if v.tipo == "correr" else (2 if v.larg > 1.25 else 1) if v.tipo == "janela" else 1); W = (a1-a0)/nf
            if v.tipo == "fixo":
                vidro(L, a0, b0, a1, b1, 0, vid)
                for i in range(1, v.q.get("montantes", 0)+1): x = a0+(a1-a0)*i/(v.q["montantes"]+1); L.add(barra(x-.02, b0, x+.02, b1, 0, .06), mt, None, None)
            elif v.tipo == "correr":               # metade das folhas recolhida: o vao fica passavel
                m = .06; ab = v.q.get("aberta", True); lado = 1 if v.q.get("recolhe", "+") == "+" else -1
                for i in range(nf):
                    c = (-.022, .022)[i % 2]; x = a0+i*W
                    if ab: k = i//2; x = (a1-(k+1)*W-.0 if lado > 0 else a0+k*W)+(.05 if i % 2 else 0)*(-lado)
                    folha_vidro(L, max(a0, x), b0, min(a1, x+W), b1, c, mt, m, vid=vid)
                if ab: livre = (a0, a1-math.ceil(nf/2)*W) if lado > 0 else (a0+math.ceil(nf/2)*W, a1); fe = (livre[1], a1) if lado > 0 else (a0, livre[0]); L.colide(fe[0], -.05, z0, fe[1], .05, z1); v.passagem = livre
                else: L.colide(a0, -.05, z0, a1, .05, z1)
            elif nf == 1: folha_vidro(L, a0, b0, a1, b1, 0, mt, vid=vid)
            else:
                for i in range(nf): folha_vidro(L, a0+i*W-(.02 if i else 0), b0, a0+(i+1)*W+(.02 if i < nf-1 else 0), b1, (-.02, .02)[i % 2], mt, vid=vid)
            if v.q.get("peitoril", 0) > .02: L.cubo(-a-.03, -v.esp/2-.025, z0-.025, a+.03, v.esp/2+.025, z0+.002, acab("soleira", None, "soleira"), "ext", None, atlas="A2", dens=.6)
            if v.fora: C.portais.append((tuple(v.c), (z0+z1)/2, tuple(-v.n*v.fora), v.larg, v.alt))
        elif v.tipo == "portao":                   # portao de garagem na parede: ripado horizontal que sobe
            n = max(3, int(round(v.alt/.20))); h = v.alt/n; anim = v.id; L.add(junta([cx(-a+.01, -.02, z0+i*h+.004, a-.01, .02, z0+(i+1)*h-.004, .003, 1, .5) for i in range(n)]), mt, None, None, f"V:{anim}"); C.portas[anim] = dict(tipo="desliza", c=[*map(float, v.c), z0], d=[0, 0, v.alt*.94], larg=v.larg, esp=v.esp, u=[*map(float, v.u)], alt=v.alt)
        else: anim = porta(L, C, v)
        _poe(C, L, v, zona)

def _poe(C, L, v, zona):
    for r in L.regs: r.zona = r.zona or zona
    L.livres = [(m, mt, z or zona, c, t) for m, mt, z, c, t in L.livres]; C.insere(L, v.c[0], v.c[1], 0, v.ang, None, v.pav.id)

def abertura(v):
    """(lado da dobradica em u: -1/+1, lado para onde a folha abre em n: -1/+1)"""
    q = v.q
    if "dobradica" in q and "folha_aberta" in q: h, f = np.array(q["dobradica"], float), np.array(q["folha_aberta"], float); return (1 if (h-v.c) @ v.u > 0 else -1), (1 if (f-v.c) @ v.n > 0 else -1)
    circ = lambda a: a is None or a.externo or any(k in (a.id+a.nome).lower() for k in ("circ", "corredor", "hall", "escada", "galeria"))
    A, B = v.lado[1], v.lado[-1]; s = 1 if circ(B) and not circ(A) else -1 if circ(A) and not circ(B) else (1 if (A.area if A else 0) < (B.area if B else 0) else -1); s = {"+": 1, "-": -1}.get(q.get("abre"), s); amb = v.lado[s]; h = -1
    if amb is not None:                              # dobradica do lado da parede mais proxima, para a folha encostar nela
        o = v.c+v.n*s*(v.esp/2+.3); L = [amb.poly.intersection(LineString([o, o+v.u*k*9])).length for k in (-1, 1)]; h = -1 if L[0] <= L[1] else 1
    return {"+": 1, "-": -1}.get(q.get("dobra"), h), s

def porta(L, C, v):
    a, z0, H = v.larg/2, v.z0, v.alt-.025; ent = v.entrada; mt = v.q.get("mat", acab("porta_entrada", None, "madeira_porta") if ent else acab("porta", None, "porta_branca")); g, esp = .06, v.esp+.03; z1 = v.z1
    L.add(junta([barra(-a-g+.015, z0, -a+.015, z1+g-.015, 0, esp), barra(a-.015, z0, a+g-.015, z1+g-.015, 0, esp), barra(-a+.015, z1-.015, a-.015, z1+g-.015, 0, esp)]), mt, None, None); hu, sn = abertura(v); v.hu, v.sn = hu, sn; nf = v.q.get("folhas", 1); W = v.larg/nf-.04; e = .04
    for f in range(nf):
        h = hu if f == 0 else -hu; ms, me = [caixa(W, e, H, .002, 1, .22).mover(W/2+.02, 0, .006)], []
        if ent:
            for i in range(max(3, int((W-.16)/.10))):
                for sy in (-1, 1): ms.append(caixa(.012, .004, H-.04, 0, 1, .4).mover(.13+i*.10, sy*(e/2+.001), .02))
            for sy in (-1, 1): me += [caixa(.035, .02, 1.15, .004, 1, .3).mover(W-.09, sy*(e/2+.055), .55), caixa(.02, .06, .02, 0, 1).mover(W-.09, sy*(e/2+.025), .75), caixa(.02, .06, .02, 0, 1).mover(W-.09, sy*(e/2+.025), 1.50)]
        else:
            for sy in (-1, 1): me += [cilindro(.024, .008, 16).graus(90, "x").mover(W-.05, sy*(e/2+.008) if sy > 0 else -(e/2), 1.0), reta((W-.05, sy*e/2, 1.0), (W-.05, sy*(e/2+.05), 1.0), .009, 8), reta((W-.045, sy*(e/2+.05), 1.0), (W-.17, sy*(e/2+.05), 1.0), .009, 8)]
        aberta = not ent and v.q.get("aberta", True); base = 0 if h < 0 else 180; alvo = 90*sn; ang = alvo if aberta else base; hx, hy = h*a, (sn*v.esp*.30 if aberta else 0)
        if aberta: hx -= h*.03
        anda = ent and not (K.APTO and v.fora); tp = f"V:{v.id}_{f}" if anda else "V"; L.add(junta(ms).graus(ang).mover(hx, hy, z0), mt, None, None, tp); L.add(junta(me).graus(ang).mover(hx, hy, z0), "metal_preto", None, None, tp)
        if aberta: d = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])*W; L.colide(min(hx, hx+d[0])-.03, min(hy, hy+d[1]), z0, max(hx, hx+d[0])+.03, max(hy, hy+d[1]), z0+H)
        elif ent and not anda: L.colide(-a if h < 0 else 0 if nf > 1 else -a, -.06, z0, a if h > 0 or nf == 1 else 0, .06, z0+H)      # porta do apartamento fica fechada: o corredor do predio nao faz parte do modelo
        if anda:
            w = v.c+v.u*hx+v.n*hy; giro = (1 if (alvo-base) % 360 < 180 else -1)*86; C.portas[f"{v.id}_{f}"] = dict(tipo="giro", h=[*map(float, w), z0], ang=giro, c=[*map(float, v.c), z0], u=[*map(float, v.u)], larg=v.larg, esp=v.esp, alt=v.alt)

# =============================================================================== guarda-corpos
def painel_vidro(C, p, q, h, base, zona, camada):
    """Folha de vidro com borda polida e dois pinos de inox."""
    p, q = np.array(p, float), np.array(q, float); u = (q-p)/np.linalg.norm(q-p); up = np.array([0, 0, 1.]); n = np.cross(u, up); n /= np.linalg.norm(n); C.add(quadri(p+up*base, q+up*base, q+up*h, p+up*h), "vidro", zona, camada, "G"); e = .005; ms = []
    for a, b in ((p+up*h, q+up*h), (p+up*base, p+up*h), (q+up*base, q+up*h)): ms.append(quadri(a-n*e, b-n*e, b+n*e, a+n*e, sub=.5)); ms.append(quadri(a+n*e, b+n*e, b-n*e, a-n*e, sub=.5))
    C.add(junta(ms), "vidro_borda", zona, camada); L = np.linalg.norm(q-p); pin = []
    for t in (min(.16, L*.2)/L, 1-min(.16, L*.2)/L):
        c = p+(q-p)*t
        for lado in (-1, 1): pin.append(caixa(.028, .010, .17+max(base, 0), .003, 1).rot(math.atan2(u[1], u[0])).mover(*(c+n*lado*.011)))
        pin.append(caixa(.05, .05, .012, .003, 1).rot(math.atan2(u[1], u[0])).mover(*c))
    C.add(junta(pin), "inox", zona, camada)

def guarda(C, pts, h, zona, camada, tipo="vidro", passo=1.15, colide=True):
    """guarda-corpo ao longo de pontos 3D (inclinado em escadas). tipo: vidro | metal | corrimao"""
    for a, b in zip(pts[:-1], pts[1:]):
        a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b-a)
        if L < .05: continue
        if tipo == "vidro":
            n = max(1, int(round(L/passo)))
            for i in range(n): painel_vidro(C, a+(b-a)*(i+.008)/n, a+(b-a)*(i+.992)/n, h, .04, zona, camada)
        else:
            z = np.array([0, 0, 1.]); ms = [reta(a+z*h, b+z*h, .021, 12, .3)]
            if tipo == "metal":
                ms.append(reta(a+z*.10, b+z*.10, .011, 8, .4)); n = max(1, int(round(L/.11)))
                for i in range(n+1): p = a+(b-a)*i/n; forte = i % 11 == 0 or i == n; ms.append(reta(p+z*(0 if forte else .10), p+z*h, .014 if forte else .006, 6, .6))
            C.add(junta(ms), DEC.get("acabamentos", {}).get("guarda_corpo", "metal_preto"), zona, camada)
        if colide:
            n = max(1, int(math.ceil(L/.35))) if min(abs(a[0]-b[0]), abs(a[1]-b[1])) > .02 or abs(a[2]-b[2]) > .05 else 1
            for i in range(n): p, q = a+(b-a)*i/n, a+(b-a)*(i+1)/n; C.colide(min(p[0], q[0])-.03, min(p[1], q[1])-.03, min(p[2], q[2]), max(p[0], q[0])+.03, max(p[1], q[1])+.03, max(p[2], q[2])+h)

def guardas(C):
    for g in CASA.get("guardas", []):
        p = K._pav(g, "guarda-corpo"); z = p.piso+g.get("base", 0); m = np.mean(g["pts"], 0); a = K.amb_em(p, *m, folga=.6); guarda(C, [(x, y, z) for x, y in g["pts"]], g.get("alt", 1.1), a.id if a else "ext", p.id, g.get("tipo", "vidro"))

# =============================================================================== escadas
ESCADAS = []
def _escadas():
    """niveis e lances de cada escada: lances em planta (primeiro ao ultimo espelho, pelo eixo) e patamares entre eles"""
    for q in CASA.get("escadas", []):
        a, b = K.PORID.get(q.get("de")), K.PORID.get(q.get("para")); za, zb = q.get("z0", a and a.piso), q.get("z1", b and b.piso); N = sum(l["espelhos"] for l in q["lances"]); e = (zb-za)/N; z = za; L = []
        for l in q["lances"]:
            p, r = np.array(l["de"], float), np.array(l["ate"], float); c = np.linalg.norm(r-p); n = l["espelhos"]; L.append(dict(p=p, u=(r-p)/c, n=n, pisada=c/max(n-1, 1), comp=c, larg=l.get("larg", q.get("larg", 1.0)), z=z)); z += n*e
        zc = a and K.amb_em(a, *L[0]["p"], folga=.8); ESCADAS.append(dict(q=q, lances=L, e=e, a=a, b=b, z0=za, z1=zb, zona=zc.id if zc else "ext", camada=a.id if a else "ext", patamares=[(K.forma(g), L[i]["z"]+L[i]["n"]*e) for i, g in enumerate(q.get("patamares", []))]))
_escadas()

def escadas(C):
    for E in ESCADAS:
        q, e = E["q"], E["e"]; M = q.get("mat", acab("escada", None, "granito")); ME = q.get("mat_espelho", M); ln = q.get("mat_lateral", M); zn, cam = E["zona"], E["camada"]; at = atlas(zn) if zn != "ext" else "A3"; k = dict(atlas=at); esp = q.get("esp", .14); gd = q.get("guarda", "vidro")
        for i, l in enumerate(E["lances"]):
            L = Cena(); w = l["larg"]/2; p, n, z0 = l["pisada"], l["n"], l["z"]; chega = i == len(E["lances"])-1; f = p*0
            topo = [(0, z0)]
            for j in range(n):
                x = j*p; z = z0+(j+1)*e; L.plano((-1, 0), -x, faixa(-w, z-e, w, z), ME, None, None, **k); topo += [(x, z)]
                if j < n-1: L.hor(box(x, -w, x+p, w), z, True, M, None, None, **k); topo += [(x+p, z)]; L.colide(x, -w, z-e if not q.get("macica", i == 0 and zn != "ext") else E["z0"], x+p, w, z)
            xe, ze = l["comp"], z0+n*e; inc = n*e/max(l["comp"], .01)
            if q.get("macica", i == 0): fundo = [(xe, z0-(0 if i == 0 else esp)), (0, z0-(0 if i == 0 else esp))]
            else: h = esp*math.sqrt(1+(e/p)**2)+e*.5; fundo = [(xe, ze-e-h+e*.5), (0, z0+e-h-e*.5)]; a, b = fundo; L.quad((a[0], -w, a[1]), (b[0], -w, b[1]), (b[0], w, b[1]), (a[0], w, a[1]), "gesso" if zn != "ext" else ln, None, None, **k)
            P = Polygon(topo+fundo).buffer(0); L.plano((0, -1), w, P, ln, None, None, **k); L.plano((0, 1), w, shapely.affinity.scale(P, -1, 1, origin=(0, 0)), ln, None, None, **k)
            if fundo[0][1] < ze-e-.02: L.plano((1, 0), xe, faixa(-w, fundo[0][1], w, ze-(.02 if chega else esp*.0)), ln, None, None, **k)
            lados = l["lados"] if "lados" in l else (q["lances"][i].get("guarda_lados") or q.get("guarda_lados", []))
            for s in lados: s = {"dir": -1, "esq": 1}[s]; guarda(L, [(-.02, s*(w-.03), z0+e), (xe+.02, s*(w-.03), ze)], q.get("guarda_alt", .92), None, None, gd)
            C.insere(L, l["p"][0], l["p"][1], 0, math.degrees(math.atan2(l["u"][1], l["u"][0])), zn, cam)
        for g, z in E["patamares"]:
            C.hor(g, z, True, M, zn, cam, **k); C.hor(g, z-esp, False, "gesso" if zn != "ext" else ln, zn, cam, **k); co = list(shapely.geometry.polygon.orient(g, 1).exterior.coords)
            for (xa, ya), (xb, yb) in zip(co[:-1], co[1:]): D = math.hypot(xb-xa, yb-ya); n = ((yb-ya)/D, (xa-xb)/D); d = n[0]*xa+n[1]*ya; s = sorted((-n[1]*xa+n[0]*ya, -n[1]*xb+n[0]*yb)); C.plano(n, d, faixa(s[0], z-esp, s[1], z), ln, zn, cam, **k)
        for g in q.get("guardas_patamar", []): z = E["patamares"][g.get("patamar", 0)][1]; guarda(C, [(x, y, z) for x, y in g["pts"]], g.get("alt", .95), zn, cam, gd)

def tudo(C):
    estrutura(C); coberturas(C); esquadrias(C); escadas(C); guardas(C)
