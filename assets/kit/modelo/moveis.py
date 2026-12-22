"""Posiciona o mobiliario de projeto/decoracao.json (moveis, cortinas, luzes) usando o catalogo. Tambem sabe a pegada de cada movel, para validar e sugerir."""
import inspect, math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

import casa as K
from casa import AMB, DEC, PAV, VAOS, camada_cima, decompoe, polys
from geo import Cena

ROT = {"+x": 90, "-x": -90, "+y": 180, "-y": 0}; DIR = {"+x": (1, 0), "-x": (-1, 0), "+y": (0, 1), "-y": (0, -1)}

def cat():
    import catalogo; return catalogo.CAT

def parede_em(a, lado, pos=None, perto=None):
    """ponto da parede do ambiente no lado pedido, na coordenada pos (y para +-x, x para +-y); sem pos: meio da maior parede desse lado"""
    d = np.array(DIR[lado], float); g = a.poly; x0, y0, x1, y1 = g.bounds; horiz = lado[1] == "x"
    if pos is None or pos == "centro":
        best = None; co = np.array(shapely.geometry.polygon.orient(max(polys(g), key=lambda q: q.area), 1).exterior.coords)
        for p, q in zip(co[:-1], co[1:]):
            L = np.linalg.norm(q-p); n = np.array([(q-p)[1], -(q-p)[0]])/max(L, 1e-9)
            if n @ d > .95 and (best is None or L > best[0]): best = (L, (p+q)/2)
        if best is None: raise K.Erro(f"{a.id}: nao ha parede no lado {lado}")
        return best[1]
    l = LineString([(x0-1, pos), (x1+1, pos)]) if horiz else LineString([(pos, y0-1), (pos, y1+1)]); r = g.intersection(l); P = [np.array(c) for s in getattr(r, "geoms", [r]) if s.geom_type == "LineString" and s.length > .01 for c in [s.coords[0], s.coords[-1]]]
    if not P: raise K.Erro(f"{a.id}: pos {pos} fica fora do ambiente no lado {lado}")
    P = [p for p in P if g.buffer(1e-3).contains(Point(p-d*.05))]; return max(P, key=lambda p: p @ d) if perto is None else min(P, key=lambda p: abs(p @ d-perto))

def resolve(q):
    """item de moveis -> dict(x, y, z, rot, L, P, H, ...) com a origem no meio das costas"""
    CAT = cat(); nm = q["peca"]
    if nm not in CAT: raise K.Erro(f"peca desconhecida: {nm} (veja: python modelo/moveis.py --lista)")
    c = CAT[nm]; a = AMB.get(q.get("amb")); L, P, H = q.get("L", c["L"]), q.get("P", c["P"]), q.get("H", c["H"]); teto = c["op"].get("teto")
    if a is None and q.get("amb") not in (None, "ext"): raise K.Erro(f"{nm}: ambiente '{q.get('amb')}' nao existe")
    if "lado" in q and not teto: p = parede_em(a, q["lado"], q.get("pos"), q.get("perto")); rot = ROT[q["lado"]]; p = p-np.array(DIR[q["lado"]])*q.get("afasta", 0)
    else:
        if "x" not in q or "y" not in q: raise K.Erro(f"{nm} em {q.get('amb')}: informe lado/pos ou x/y/rot")
        rot = q.get("rot", 0); t = math.radians(rot); p = np.array([q["x"], q["y"]], float)-(np.array([-math.sin(t), math.cos(t)])*P/2 if not c["costas"] and not teto else 0)
    if a is not None: z = a.forro if teto else a.z
    else:
        from externos import solo
        z = q["z_abs"] if "z_abs" in q else solo(*p)
    return dict(nome=nm, a=a, x=float(p[0]), y=float(p[1]), z=z+q.get("sobe", 0), rot=rot, L=L, P=P, H=H, teto=teto, c=c, alto=q.get("alto", min(c["alto"], H) if H else 0), op={**{k: v for k, v in q.items() if k not in ("peca", "amb", "lado", "pos", "perto", "afasta", "x", "y", "rot", "L", "P", "H", "sobe", "z_abs", "alto", "nota")}, **({"teto": a.forro-a.z} if "teto" in inspect.signature(c["f"]).parameters and a is not None else {})})

def pegada(r, folga=0.0):
    """retangulo ocupado em planta"""
    t = math.radians(r["rot"]); u, v = np.array([math.cos(t), math.sin(t)]), np.array([-math.sin(t), math.cos(t)]); o = np.array([r["x"], r["y"]]); a, b, c = r["L"]/2+folga, -folga*0, r["P"]+folga; return Polygon([o-u*a+v*b, o+u*a+v*b, o+u*a+v*c, o-u*a+v*c])

def poe_item(C, q):
    r = resolve(q); a = r["a"]; T = Cena(); T.prototipos = C.prototipos; r["c"]["f"](T, r["L"], r["P"], r["H"], **r["op"])
    for g in T.regs:
        if g.atlas in ("A0", "A1", "A2", None): g.atlas = "A4"
    C.insere(T, r["x"], r["y"], r["z"], r["rot"], a.id if a else "ext", ("ext" if a is None else camada_cima(a.pav) if r["teto"] else a.pav.id))

# ------------------------------------------------------------------ cortinas (no referencial do vao: x ao longo da parede)
def cortinas(C):
    from pecas import cortina, cortina_laco, trilho
    L_ = DEC.get("cortinas", []); auto = L_ == "auto"; L_ = [] if auto else L_
    if auto:
        for v in VAOS:
            if v.fora and v.amb and v.tipo in ("janela", "fixo", "correr", "porta_vidro") and v.larg >= 1.1 and not v.amb.q.get("molhado") and not any(k in (v.amb.id+v.amb.nome).lower() for k in ("cozinha", "servi", "lavander", "circ", "escada", "gourmet", "garag")): L_.append({"vao": v.id, "tipo": "laco" if "sala" in v.amb.id and v.larg < 2 else "pano"})
    for i, q in enumerate(L_):
        v = next((v for v in VAOS if v.id == q["vao"]), None)
        if v is None: raise K.Erro(f"cortina: vao {q['vao']} nao existe")
        a = v.amb; s = -v.fora or 1; c = s*(v.esp/2+.10); T = Cena(); w = v.larg/2+q.get("sobra", .22); e = v.c+v.n*s*(v.esp/2+.12); lim = a.poly.intersection(LineString([e-v.u*w, e+v.u*w])); xs = [(np.array(p)-v.c) @ v.u for l in getattr(lim, "geoms", [lim]) for p in getattr(l, "coords", [])]; s0, s1 = (max(-w, min(xs))+.01, min(w, max(xs))-.01) if xs else (-w, w); z0 = a.z+q.get("base", .015); z1 = a.forro-.015; tp = q.get("tipo", "pano"); mt = q.get("mat", "voal" if tp == "voal" else "cortina")
        if tp == "voal": cortina(T, "y", s0, s1, c, z0, z1, None, None, i, mt, .13, .028)
        elif tp == "laco": k = (s1-s0)*.42; cortina_laco(T, "y", s0, s0+k, -1, c, z0, z1, None, None, i, mt); cortina_laco(T, "y", s1-k, s1, 1, c, z0, z1, None, None, i+50, mt)
        else: k = min(.55, (s1-s0)*.20); cortina(T, "y", s0, s0+k, c, z0, z1, None, None, i, mt); cortina(T, "y", s1-k, s1, c, z0, z1, None, None, i+50, mt); trilho(T, "y", s0, s1, c, z1, None, None)
        T.colisores = []; C.insere(T, v.c[0], v.c[1], 0, v.ang, a.id, a.pav.id)

# ------------------------------------------------------------------ iluminacao embutida automatica
def grade_spots(a, passo=1.55):
    out = []; g = a.poly.buffer(-.38, join_style=2); cima = PAV[a.pav.i+1] if a.pav.i+1 < len(PAV) else None
    if cima is not None: g = g.difference(cima.vazio.buffer(.15))
    for x0, y0, x1, y1 in sorted(decompoe(g), key=lambda r: -(r[2]-r[0])*(r[3]-r[1])):
        w, h = x1-x0, y1-y0
        if w*h < .12 and out: continue
        nx, ny = max(1, round((w+.4)/passo)), max(1, round((h+.4)/passo))
        for i in range(nx):
            for j in range(ny):
                p = (x0+w*(i+.5)/nx, y0+h*(j+.5)/ny)
                if all(math.dist(p, q) > passo*.6 for q in out): out.append(p)
    return out
def luzes(C):
    from catalogo import CAT
    cfg = DEC.get("luz_ambientes", {})
    for a in AMB.values():
        q = cfg.get(a.id, cfg.get("padrao", "auto"))
        if q == "nenhuma" or a.q.get("coberto") is False or (a.escada and not grade_spots(a)): continue
        q = {} if q == "auto" else q; P = q.get("em") or grade_spots(a, q.get("passo", 1.55)); pot = q.get("pot", min(18, max(9, 15*a.area/max(len(P), 1)/2.4)))
        for x, y in P: T = Cena(); CAT["spot_embutido"]["f"](T, .1, .1, 0, pot=pot*(1.6 if a.externo else 1)); C.insere(T, x, y, a.forro, 0, a.id, camada_cima(a.pav))

def tudo(C):
    erros = []
    for i, q in enumerate(DEC.get("moveis", [])):
        try: poe_item(C, q)
        except K.Erro as e: erros.append(f"moveis[{i}]: {e}")
    if erros: raise K.Erro("\n".join(erros))
    cortinas(C); luzes(C)

if __name__ == "__main__":      # lista do catalogo, com medidas padrao e opcoes
    for n, c in cat().items(): s = [p for p in str(inspect.signature(c["f"]))[1:-1].split(", ")[4:] if not p.startswith("**")]; print(f"{n:22s} {c['L']:.2f} x {c['P']:.2f} x {c['H']:.2f} {'parede' if c['costas'] else 'teto  ' if c['op'].get('teto') else 'solto '} {c['doc'].splitlines()[0] if c['doc'] else ''}  [{', '.join(s)}]")
