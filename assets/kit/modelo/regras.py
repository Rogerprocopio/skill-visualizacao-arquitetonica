"""Regras de ocupacao dos ambientes: o que cada porta, janela e escada exige livre. Usado por sugere.py (decoracao automatica) e valida.py."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

import casa as K
from casa import AMB, PAV, VAOS, polys

PASSA = ("porta", "vao", "correr", "porta_vidro", "portao")
def _ret(o, u, n, a, b, c, d):
    """retangulo no referencial (u, n) com origem o: u em [a, b], n em [c, d]"""
    return Polygon([o+u*a+n*c, o+u*b+n*c, o+u*b+n*d, o+u*a+n*d])

def zonas(a):
    """[(poligono, altura maxima permitida, motivo)] do ambiente"""
    from arquitetura import ESCADAS, abertura
    out = []
    for v in a.pav.vaos:
        for s in (1, -1):
            if v.lado[s] is not a and not (v.fora == 0 and v.lado[s] is None and v.planta.buffer(.1).intersects(a.poly)): continue
            n = v.n*s; o = v.c+n*v.esp/2; l = v.larg/2
            if v.tipo in PASSA:
                prof = .85 if v.tipo in ("porta", "vao") else .70; out.append((_ret(o, v.u, n, -l-.02, l+.02, -.02, prof), .05, f"passagem de {v.id}"))
                if v.tipo == "porta" and not v.entrada and v.q.get("aberta", True):
                    h, sn = abertura(v)
                    if sn == s: out.append((_ret(o, v.u, n, h*l-.09, h*l+.09, -.02, v.larg+.02), .05, f"folha da porta {v.id}"))
            else: out.append((_ret(o, v.u, n, -l, l, -.02, .40), v.z0-a.z+.02, f"janela {v.id}"))
    for E in ESCADAS:
        for l, dz in ((E["lances"][0], -1), (E["lances"][-1], 1)):
            z = E["z0"] if dz < 0 else E["z1"]
            if abs(z-a.z) > .3: continue
            u = np.array(l["u"]); o = l["p"] if dz < 0 else l["p"]+u*l["comp"]; n = np.array([-u[1], u[0]]); g = _ret(np.array(o), n, u*dz, -l["larg"]/2, l["larg"]/2, 0, .9)
            if g.intersects(a.poly): out.append((g, .05, "acesso da escada"))
        for l in E["lances"]:
            u = np.array(l["u"]); n = np.array([-u[1], u[0]]); g = _ret(np.array(l["p"]), u, n, 0, l["comp"], -l["larg"]/2, l["larg"]/2)
            if E["z0"]-.3 < a.z < E["z1"]-.3 and g.intersects(a.poly): out.append((g, .0, "escada"))
    vz = a.poly.intersection(a.pav.vazio)
    if polys(vz): out.append((vz, .0, "vazio (sem piso)"))
    return out

def acessos(a):
    """pontos por onde se entra e sai do ambiente: [(nome, ponto)]"""
    from arquitetura import ESCADAS
    out = []
    for v in a.pav.vaos:
        for s in (1, -1):
            if v.lado[s] is a and v.tipo in PASSA: m = v.c+v.u*(sum(getattr(v, "passagem", (0, 0)))/2); out.append((v.id, m+v.n*s*(v.esp/2+.32)))
    for E in ESCADAS:
        for l, dz, z in ((E["lances"][0], -1, E["z0"]), (E["lances"][-1], 1, E["z1"])):
            p = np.array(l["p"])+np.array(l["u"])*(l["comp"]*(dz > 0)+dz*.32)
            if abs(z-a.z) < .3 and a.poly.contains(Point(p)): out.append(("escada", p))
    for b in a.pav.ambs:                             # ambiente integrado: sem parede entre os dois
        if b is not a and abs(b.z-a.z) < .3:
            L = [g for g in getattr(a.poly.buffer(.02).intersection(b.poly.buffer(.02)), "geoms", [a.poly.buffer(.02).intersection(b.poly.buffer(.02))]) if g.area > .02]
            if L: c = max(L, key=lambda g: g.area).centroid; q = shapely.ops.nearest_points(a.poly.buffer(-.3), c)[0] if not a.poly.buffer(-.3).is_empty else c; out.append((b.nome, np.array([q.x, q.y])))
    return out
def presos(a, pegs, r=.25):
    """moveis que impedem ir de um acesso a outro. pegs: [(pegada, altura, nome)]. Devolve (acesso1, acesso2, [nomes que, tirados, liberam]) ou None"""
    A = acessos(a)
    if len(A) < 2: return None
    base = a.poly.buffer(.02, join_style=2).difference(a.pav.vazio)
    def grupos(P):
        g = base.difference(unary_union([p for p, h, _ in P if h > .05]) if P else Polygon()).buffer(-r); C = polys(g); out = {}
        for i, p in A: d = [(c.distance(Point(p)), k) for k, c in enumerate(C)]; out[i] = min(d)[1] if d and min(d)[0] < .22 else -1-len(out)
        return out
    limpo, cheio = grupos([]), grupos(pegs); ref = [i for i, _ in A]
    for x in range(len(ref)):
        for y in range(x+1, len(ref)):
            i, j = ref[x], ref[y]
            if limpo[i] == limpo[j] and cheio[i] != cheio[j]:
                livra = []
                for k in range(len(pegs)):
                    t = grupos(pegs[:k]+pegs[k+1:])
                    if t[i] == t[j]: livra.append(pegs[k][2])
                return i, j, livra
    return None

def sala_limpa(a, tol=.012): return a.poly.buffer(tol, join_style=2)

def problemas(a, r, f, Z=None, janela=True):
    """motivos pelos quais a peca resolvida r, com pegada f, nao cabe bem no ambiente a"""
    out = []
    if r["teto"]:
        if not a.poly.contains(Point(r["x"], r["y"])): out.append("fora do ambiente")
        return out
    fora = f.difference(sala_limpa(a, .03)).area
    if fora > .004: out.append(f"{fora:.2f} m2 fora do ambiente (paredes ou limite)")
    if r["alto"] > .05 or r["c"]["costas"]:
        for g, h, m in Z if Z is not None else zonas(a):
            i = f.intersection(g).area; jan = m.startswith("janela")
            if (r["H"] if r["c"]["costas"] and jan else r["alto"]) > h and i > (.03 if jan else .012) and (janela or not jan):
                if jan and (r["op"].get("janela") or (r["nome"] == "box_banho" and h > 1.1) or r["nome"] in ("cama_casal", "cama_solteiro") and h > .85 or r["alto"] == 0 and "z" in r["op"] and r["op"]["z"]+r["H"]/2 < h): continue
                out.append(f"tapa a {m}" if jan else f"bloqueia {m}")
    return out
