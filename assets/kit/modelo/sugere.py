"""Primeira decoracao, automatica: escolhe e posiciona moveis em cada ambiente respeitando portas, janelas, escadas e circulacao. Grava projeto/decoracao.json.
E um ponto de partida para revisar com os olhos (previas) e com as referencias, nao o resultado final.
uso: python modelo/sugere.py [--estilo contemporaneo|aconchegante|minimalista] [--so amb1,amb2] [--sobrescreve]"""
import json, math, os, sys
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import casa as K
import regras
from casa import AMB, PAV, VAOS, polys
from moveis import DIR, ROT, cat, pegada, resolve

ESTILOS = {
    "contemporaneo": dict(acab={"piso": "porcelanato", "piso_molhado": "piso_banho", "piso_externo": "porc_externo", "parede": "parede", "parede_molhado": "revest_banho", "forro": "gesso", "rodape": "rodape", "esquadria": "aluminio", "porta": "porta_branca", "porta_entrada": "madeira_porta", "soleira": "soleira", "escada": "madeira_degrau", "guarda_corpo": "metal_preto", "fachada": "branco"}, quarto="piso_madeira", painel="freijo", marc="carvalho", pedra="granito", sofa="tecido_greige", tapete="tapete_cinza"),
    "aconchegante": dict(acab={"piso": "piso_madeira", "piso_molhado": "piso_banho", "piso_externo": "porc_externo", "parede": "parede", "parede_molhado": "revest_banho", "forro": "gesso", "rodape": "rodape", "esquadria": "aluminio", "porta": "porta_branca", "porta_entrada": "madeira_porta", "soleira": "soleira", "escada": "madeira_degrau", "guarda_corpo": "metal_preto", "fachada": "branco"}, quarto="piso_madeira", painel="nogueira", marc="freijo", pedra="granito_veio", sofa="couro_bege", tapete="tapete_listrado"),
    "minimalista": dict(acab={"piso": "porcelanato", "piso_molhado": "porcelanato", "piso_externo": "porc_externo", "parede": "parede", "parede_molhado": "marmore", "forro": "gesso", "rodape": "rodape", "esquadria": "aluminio", "porta": "porta_branca", "porta_entrada": "porta_branca", "soleira": "quartzo", "escada": "quartzo", "guarda_corpo": "metal_preto", "fachada": "branco"}, quarto="piso_madeira", painel="carvalho_claro", marc="laca_off", pedra="quartzo", sofa="tecido_greige", tapete="tapete_cinza")}

TIPOS = [("gourmet", "gourmet churras"), ("lavabo", "lavabo"), ("banheiro", "banh wc bwc bath sanit"), ("servico", "servi lavander"), ("garagem", "garag carro abrigo"), ("cozinha", "cozinha copa kitchen"), ("closet", "closet vestir"), ("suite", "suite suíte master"), ("bebe", "bebe bebê"), ("infantil", "infant crian kids filh"), ("quarto", "quarto dormit bedroom"), ("escritorio", "escrit office home estud"), ("jantar", "jantar"), ("sala", "sala estar living tv"), ("escada", "escada"), ("circulacao", "circ hall corredor galeria"), ("deposito", "deposit despensa dispensa"), ("varanda", "varand sacada terra")]
def tipo(a):
    if a.q.get("tipo"): return a.q["tipo"]
    s = (a.id+" "+a.nome).lower(); return next((t for t, ks in TIPOS if any(k in s for k in ks.split())), "outro")

class Sala:
    """estado de ocupacao de um ambiente enquanto os moveis sao postos"""
    def __init__(s, a):
        s.a, s.Z, s.postos, s.itens = a, regras.zonas(a), [], []; s.g = regras.sala_limpa(a); shapely.prepare(s.g)
        co = np.array(shapely.geometry.polygon.orient(max(polys(shapely.simplify(a.poly, .002)), key=lambda q: q.area), 1).exterior.coords); s.arestas = []
        for p, q in zip(co[:-1], co[1:]):
            L = np.linalg.norm(q-p)
            if L < .4: continue
            n = np.array([(q-p)[1], -(q-p)[0]])/L; l = next((k for k, d in DIR.items() if n @ np.array(d) > .999), None)
            if l: s.arestas.append((l, p, q, L))
        s.portas = [v for v in a.pav.vaos if (v.lado[1] is a or v.lado[-1] is a) and v.tipo in regras.PASSA]; s.jans = [v for v in a.pav.vaos if (v.lado[1] is a or v.lado[-1] is a) and v.tipo not in ("porta", "vao", "portao")]
    def solida(s, l, x, L):
        """ha alvenaria atras de todo o trecho?"""
        p, q, _ = next((p, q, n) for k, p, q, n in s.arestas if k == l and min(p[1 if l[1] == "x" else 0], q[1 if l[1] == "x" else 0])-1e-6 <= x <= max(p[1 if l[1] == "x" else 0], q[1 if l[1] == "x" else 0])+1e-6); d = np.array(DIR[l])*.05
        r = LineString([(p[0]+d[0], x-L/2+.02), (p[0]+d[0], x+L/2-.02)]) if l[1] == "x" else LineString([(x-L/2+.02, p[1]+d[1]), (x+L/2-.02, p[1]+d[1])]); return r.difference(s.a.pav.alv).length < .03
    def cabe(s, q, frente=0.0, folga=0.02):
        try: r = resolve(q)
        except K.Erro: return None
        f = pegada(r)
        if regras.problemas(s.a, r, f, s.Z): return None
        for g, h in s.postos:
            if h > .03 and r["alto"] > .03 and f.buffer(folga, join_style=2).intersection(g).area > 1e-4: return None
        if frente:
            t = math.radians(r["rot"]); v = np.array([-math.sin(t), math.cos(t)]); fr = shapely.affinity.translate(shapely.affinity.scale(f, .999, .999), *(v*frente)).difference(f)
            if fr.difference(s.g).area > .03*fr.area or any(h > .1 and fr.intersection(g).area > .06*fr.area for g, h in s.postos): return None
        return r, f
    def poe(s, q, ocupa=None):
        r = resolve(q); s.itens.append(q); s.postos.append((ocupa or pegada(r), r["alto"])); return r
    def encosta(s, peca, Ls=None, frente=.6, nota=None, lados=None, passo=.05, extra=0, **op):
        """melhor posicao da peca junto a uma parede; Ls: larguras a tentar, da preferida para a menor; extra: largura somada (criados-mudos)"""
        c = cat()[peca]; P = op.get("P", c["P"])
        for L in Ls or [c["L"]]:
            W = L+extra; best = None
            for l, p, q, n in s.arestas:
                if lados and l not in lados or n < W-.015: continue
                k = 1 if l[1] == "x" else 0; a, b = sorted((p[k], q[k])); X = np.unique(np.round(np.append(np.arange(a+W/2, b-W/2+1e-6, passo), [(a+b)/2, b-W/2, a+W/2]), 3))
                for x in X:
                    x = float(min(max(x, a+W/2), b-W/2)); it = {"peca": peca, "amb": s.a.id, "lado": l, "pos": round(x, 3), **({"L": round(L, 3)} if L != c["L"] else {}), **op}
                    if not s.solida(l, x, W): continue
                    if extra:
                        g = pegada(resolve({**it, "L": W, "P": min(P, .5)}))
                        if any(h > .03 and g.intersection(z).area > 1e-4 for z, h in s.postos) or any(m[0] != "j" and g.intersection(z).area > .01 for z, h, m in s.Z): continue
                    r = s.cabe(it, frente)
                    if r is None: continue
                    c_ = np.array(r[1].centroid.coords[0]); v = -abs(x-(a+b)/2)/n*.8+(nota(it, r[0], c_, l, (a, b)) if nota else 0)
                    if best is None or v > best[0]+1e-9: best = (v, it)
            if best:
                r = s.poe(best[1])
                if extra: s.postos.append((pegada(resolve({**best[1], "L": L+extra, "P": .5})), .6))
                return best[1], r
        return None
    def solto(s, peca, L=None, P=None, folga=.6, nota=None, rots=(0,), passo=.1, alvo=None, **op):
        c = cat()[peca]; L, P = L or c["L"], P or c["P"]; x0, y0, x1, y1 = s.a.poly.bounds; best = None
        for x in np.arange(x0+.2, x1, passo):
            for y in np.arange(y0+.2, y1, passo):
                for rot in rots:
                    it = {"peca": peca, "amb": s.a.id, "x": round(float(x), 2), "y": round(float(y), 2), **({"rot": rot} if rot else {}), **({"L": L} if L != c["L"] else {}), **({"P": P} if P != c["P"] else {}), **op}; r = resolve(it); f = pegada(r); F = f.buffer(folga, join_style=2)
                    if F.difference(s.g).area > .02*F.area or any(h > .03 and F.intersection(g).area > 1e-3 for g, h in s.postos) or any(m[0] != "j" and f.buffer(min(folga, .3), join_style=2).intersection(g).area > 1e-3 for g, h, m in s.Z): continue
                    v = nota((x, y), rot) if nota else -math.dist((x, y), alvo or s.a.poly.centroid.coords[0])
                    if best is None or v > best[0]: best = (v, it, F if peca == "mesa_jantar" else f)
        if best: s.poe(best[1], best[2]); return best[1]

longe = lambda s, k=.25: (lambda it, r, c, l, ab: k*min([math.dist(c, v.c) for v in s.portas] or [0]))
def canto(s, peca="planta_vaso", **op):
    """planta num canto livre, de preferencia perto de janela"""
    best = None; L = op.get("L", .45)
    for p in np.array(shapely.simplify(s.a.poly, .01).exterior.coords)[:-1]:
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = p[0]+sx*(L/2+.12), p[1]+sy*(L/2+.12); it = {"peca": peca, "amb": s.a.id, "x": round(float(x), 2), "y": round(float(y), 2), **op}
                if s.cabe(it, folga=.10) is None: continue
                v = -min([math.dist((x, y), v.c) for v in s.jans] or [3])+.2*min([math.dist((x, y), v.c) for v in s.portas] or [3])
                if best is None or v > best[0]: best = (v, it)
    if best: s.poe(best[1])

def estar(s, E, jantar=None):
    """TV e sofa frente a frente; jantar: ponto que a zona de estar deve deixar livre"""
    a = s.a; best = None
    for Lt in (3.0, 2.4, 1.8):
        for l, p, q, n in s.arestas:
            if n < Lt: continue
            k = 1 if l[1] == "x" else 0; u, v = sorted((p[k], q[k])); d = np.array(DIR[l], float); e = np.array([abs(d[1]), abs(d[0])])
            for x in np.arange(u+Lt/2, v-Lt/2+1e-6, .1):
                tv = {"peca": "painel_tv", "amb": a.id, "lado": l, "pos": round(float(x), 2), "L": Lt, "mat": E["painel"], "estilo": "ripado" if Lt > 2 else "liso"}
                if not s.solida(l, x, Lt) or s.cabe(tv) is None: continue
                w = np.array([p[0], x] if k else [x, p[1]], float); r = LineString([w-d*.02, w-d*30]).intersection(a.poly); D = max((g.length for g in getattr(r, "geoms", [r]) if g.distance(Point(w)) < .1), default=0)
                if D < 2.7: continue
                enc = D < 4.7; dist = (D-.97 if enc else 3.0)     # distancia da parede da TV a frente do sofa
                for Ls in (2.8, 2.4, 2.0, 1.7):
                    c = w-d*(dist+.475); rot = {"+x": -90, "-x": 90, "+y": 0, "-y": 180}[l]; so = {"peca": "sofa", "amb": a.id, "x": round(float((c+d*(-.475))[0]), 3), "y": round(float((c-d*.475)[1]), 3), "rot": rot, "L": Ls, "mat": E["sofa"]}
                    if s.cabe(so) is None: continue
                    zona = LineString([w, w-d*(dist+.95)]).buffer(max(Ls, Lt)/2, cap_style=2); m = zona.difference(s.g).area
                    if m > .1*zona.area: continue
                    port = sum(zona.intersection(g).area for g, h, mt in s.Z if mt[0] != "j"); nota = 1.2*enc+.5*(Lt > 2)+.25*Ls-1.6*port-abs(x-(u+v)/2)*.12+(.45*math.dist(zona.centroid.coords[0], jantar) if jantar is not None else 0)-.9*sum(1 for v_ in s.jans if v_.fora and v_.larg > 1.5 and abs(v_.n @ d) > .9 and (v_.c-w) @ d < -1)
                    if not enc and not s.g.contains(Point(*(w-d*(dist+1.75)))): nota -= 1.5
                    if best is None or nota > best[0]: best = (nota, tv, so, w, d, e, dist, Ls, enc, l)
                    break
        if best: break
    if not best: return None
    _, tv, so, w, d, e, dist, Ls, enc, l = best; s.poe(tv); s.poe(so); rot = 0 if abs(d[1]) > .5 else 90
    c = w-d*(dist-.95); s.poe({"peca": "tapete", "amb": a.id, "x": round(float(c[0]), 2), "y": round(float(c[1]), 2), "rot": rot, "L": round(min(Ls+.3, 2.9), 2), "P": 1.9, "mat": E["tapete"]}); c = w-d*(dist-.75); mc = {"peca": "mesa_centro", "amb": a.id, "x": round(float(c[0]), 2), "y": round(float(c[1]), 2), "rot": rot}
    if s.cabe(mc): s.poe(mc)
    for sg in (1, -1):
        c = w-d*(dist-1.0)+e*sg*(Ls/2+.15); olha = math.degrees(math.atan2(*( (w-d*(dist-.75))-c)[::-1]))-90; po = {"peca": "poltrona", "amb": a.id, "x": round(float(c[0]), 2), "y": round(float(c[1]), 2), "rot": round(olha)}
        if s.cabe(po, folga=.12): s.poe(po); break
    for sg in (1, -1):
        c = w-d*(dist+.45)+e*sg*(Ls/2+.32); ml = {"peca": "mesa_lateral", "amb": a.id, "x": round(float(c[0]), 2), "y": round(float(c[1]), 2)}
        if s.cabe(ml): s.poe(ml); break
    if enc:
        op = {"+x": "-x", "-x": "+x", "+y": "-y", "-y": "+y"}[l]; qd = {"peca": "quadro_parede", "amb": a.id, "lado": op, "pos": round(float(w[1] if l[1] == "x" else w[0]), 2), "L": 1.2, "H": .8, "z": 1.65}
        try:
            if s.solida(op, qd["pos"], 1.2) and s.cabe(qd): s.itens.append(qd)
        except StopIteration: pass
    return True

def jantar(s, E, alvo=None):
    for L, P, n, forma in ((2.4, 1.05, 8, "oval"), (2.0, 1.0, 6, "oval"), (1.6, .9, 4, "retangular"), (1.1, 1.1, 4, "redonda")):
        it = s.solto("mesa_jantar", L, P, .78, rots=(0, 90) if L != P else (0,), alvo=alvo, lugares=n, forma=forma)
        if it: s.itens.append({"peca": "pendente", "amb": s.a.id, "x": it["x"], "y": it["y"], "modelo": "rattan" if E["marc"] == "freijo" else "globos", "queda": round(max(.5, s.a.forro-s.a.z-1.85), 2)}); return it

def sala(s, E):
    a = s.a; coz = next((v for v in s.portas for o in v.lado.values() if o is not None and o is not a and tipo(o) in ("cozinha", "gourmet")), None); junto = a.area > 21 and tipo(a) != "jantar"; alvo = tuple(float(t) for t in coz.c) if coz else None
    if tipo(a) == "jantar": jantar(s, E, alvo); s.encosta("aparador", [1.8, 1.4], .7, longe(s))
    else:
        if junto and alvo is None: x0, y0, x1, y1 = a.poly.bounds; alvo = ((x0+x1)/2, y1) if y1-y0 > x1-x0 else (x1, (y0+y1)/2)
        if "cozinha" in (a.id+a.nome).lower() or "kitchen" in (a.id+a.nome).lower():      # sala e cozinha no mesmo ambiente: linha de cozinha na parede mais longe do vidro grande
            vid = [v for v in s.portas+s.jans if v.fora and v.larg > 1.5]; nt = lambda it, r, c, l, ab: .5*min([math.dist(c, v.c) for v in vid] or [0]); L_ = sum(q["peca"] == "refrigerador" for q in s.itens); b = None
            for L in (3.2, 2.8, 2.4, 2.0, 1.6):
                b = s.encosta("bancada_cozinha", [L], .85, nt, mat=E["marc"], pedra=E["pedra"])
                if b: break
            if b: c0 = np.array([b[1]["x"], b[1]["y"]]); s.encosta("refrigerador", None, .8, lambda it, r, c, l, ab: -math.dist(c, c0)); alvo = tuple(float(t) for t in c0-np.array(DIR[b[0]["lado"]], float)*2.2)
        estar(s, E, alvo if junto else None)
        if junto: jantar(s, E, alvo); s.encosta("aparador", [1.8, 1.4], .7, longe(s))
    canto(s)

def cozinha(s, E):
    W = cat(); parede = sorted(s.arestas, key=lambda t: -t[3]); s0 = len(s.itens)
    ref = s.encosta("refrigerador", None, .8, lambda it, r, c, l, ab: 1.2*(min(abs(it["pos"]-ab[0]), abs(it["pos"]-ab[1])) < .47)*1.0+.25*(ab[1]-ab[0])+abs(it["pos"]-(ab[0]+ab[1])/2)/(ab[1]-ab[0])*.8); lr = ref[0]["lado"] if ref else None
    if ref and next(n for l, *_, n in parede if l == lr) > 3.4: s.encosta("torre_quente", None, .8, lambda it, r, c, l, ab: -3*math.dist(c, (ref[1]["x"], ref[1]["y"]))+4*(l == lr))
    def bancada(Ls, aereo):
        def nota(it, r, c, l, ab): j = sum(1 for v in s.jans if abs(v.n @ np.array(DIR[l])) > .9 and pegada(r).distance(Point(v.c)) < .3); return .9*j+(1.0 if l == lr else 0)-(.0 if not ref else .15*math.dist(c, (ref[1]["x"], ref[1]["y"])))
        return s.encosta("bancada_cozinha", Ls, .8, nota, mat=E["marc"], pedra=E["pedra"], **({} if aereo else {"janela": True, "coifa": False}))
    Ls = [3.6, 3.2, 2.8, 2.4, 2.0, 1.6, 1.2]; b = None
    for L in Ls:
        b = bancada([L], False) if s.jans else bancada([L], True)
        if b: break
    if b:
        it, r = b; f = pegada(r); toca = any(m.startswith("janela") and f.intersection(g).area > .02 for g, h, m in s.Z)
        if not toca: it.pop("janela", None); it.pop("coifa", None)
        d = np.array(DIR[it["lado"]], float); L = it.get("L", 2.6)
        for Li, bq in ((2.2, 3), (1.8, 3), (1.5, 2)):
            for dx in (0, .2, -.2, .4, -.4, .6, -.6):
                o = np.array([r["x"], r["y"]])-d*(.62+1.05+.45)+np.array([abs(d[1]), abs(d[0])])*dx; i = {"peca": "ilha", "amb": s.a.id, "x": round(float(o[0]), 2), "y": round(float(o[1]), 2), "rot": ROT[it["lado"]], "L": Li, "banquetas": bq, "pedra": "granito_veio" if E["pedra"] == "granito" else E["pedra"]}
                if s.cabe(i, frente=1.05, folga=.85): s.poe(i); [s.itens.append({"peca": "pendente", "amb": s.a.id, "x": round(float(o[0]+abs(d[1])*t), 2), "y": round(float(o[1]+abs(d[0])*t), 2), "modelo": "tubo", "queda": round(s.a.forro-s.a.z-1.75, 2)}) for t in (-Li/4, Li/4)]; return
    if s.a.area > 9: s.solto("mesa_jantar", 1.1, 1.1, .72, lugares=4, forma="redonda")

def quarto(s, E, t):
    a = s.a; cama = "cama_solteiro" if t == "infantil" or a.area < 8 else "cama_casal"
    def nota(it, r, c, l, ab): jan = any(v.fora and abs(v.n @ np.array(DIR[l])) > .9 and pegada(r).buffer(.2).intersects(v.planta) for v in s.jans); return .30*min([math.dist(c, v.c) for v in s.portas] or [0])-1.2*jan+.15*(ab[1]-ab[0])
    if t == "bebe": s.encosta("berco", None, .7, nota); s.encosta("guarda_roupa", [1.8, 1.4, 1.0], .7, longe(s)); s.encosta("aparador", [1.4, 1.2], .7); canto(s, especie="folhagem", L=.4); return
    b = s.encosta(cama, None, .55, nota, extra=1.06 if cama == "cama_casal" else .55, **({"teto": round(a.forro-a.z, 2)} if cama == "cama_casal" else {})) or s.encosta(cama, [1.5] if cama == "cama_casal" else [.9], .45, nota, extra=0, **({"criados": False} if cama == "cama_casal" else {"criado_": False}))
    g = s.encosta("guarda_roupa", [3.0, 2.4, 2.0, 1.6, 1.2], .65, lambda it, r, c, l, ab: .15*min([math.dist(c, v.c) for v in s.jans] or [0]), H=min(2.6, round(a.forro-a.z-.05, 2)), **({"vidro": True} if t == "suite" else {}))
    if b:
        d = DIR[b[0]["lado"]]; op = {(1, 0): "-x", (-1, 0): "+x", (0, 1): "-y", (0, -1): "+y"}[d]; r = b[1]
        if t == "suite" and a.area > 12: s.encosta("painel_tv", [1.8], .75, lambda it, r_, c, l, ab: -1.5*abs((c-np.array([r["x"], r["y"]])) @ np.array([abs(d[1]), abs(d[0])])), lados=[op], estilo="liso", mat=E["painel"], polegadas=55)
        c = np.array([r["x"], r["y"]])-np.array(d)*1.55; s.itens.insert(0, {"peca": "tapete", "amb": a.id, "x": round(float(c[0]), 2), "y": round(float(c[1]), 2), "rot": 0 if abs(d[1]) else 90, "L": 2.6 if cama == "cama_casal" else 1.8, "P": 1.7, "mat": E["tapete"]})
        x, y = shapely.ops.nearest_points(a.poly.buffer(-1.32, join_style=2), Point(c))[0].coords[0] if polys(a.poly.buffer(-1.32, join_style=2)) else c; s.itens[0].update(x=round(x, 2) if abs(d[1]) else s.itens[0]["x"], y=round(y, 2) if abs(d[0]) else s.itens[0]["y"])
    e = s.encosta("penteadeira" if t == "suite" else "escrivaninha", [1.3, 1.1], .8, lambda it, r, c, l, ab: longe(s)(it, r, c, l, ab)-1.5*(t == "suite" and any(pegada(r).distance(Point(v.c)) < .6 for v in s.jans)))
    if e and t != "suite" and any(pegada(e[1]).buffer(.15).intersects(v.planta) for v in s.jans): e[0]["prateleira_"] = False
    canto(s, especie="folhagem" if t == "infantil" else "pachira")

def banheiro(s, E, t):
    a = s.a
    if t != "lavabo":
        cand = sorted((n, l) for l, p, q, n in s.arestas if .8 <= n <= 2.3); ok = None
        for n, l in cand: ok = ok or s.encosta("box_banho", [round(n-.004, 3)], .45, lambda it, r, c, l_, ab: .5*min([math.dist(c, v.c) for v in s.portas] or [0]), lados=[l])
        if not ok: s.encosta("box_banho", [1.3, 1.1, .9], .45, lambda it, r, c, l, ab: 1.5*(min(abs(it["pos"]-ab[0]), abs(it["pos"]-ab[1])) < it.get("L", 1.3)/2+.02)+longe(s)(it, r, c, l, ab))
    b = s.encosta("bancada_banho", ([1.6, 1.3] if t != "lavabo" and a.area > 5 else [])+[1.1, .9, .7, .6], .55, None if t == "lavabo" else longe(s, -.1), pedra="quartzo")
    if b and b[0].get("L", 1) >= 1.6: b[0]["cubas"] = 2
    s.encosta("vaso_sanitario", None, .5, longe(s, .12)); s.encosta("toalheiro", None, 0)

def mobilia(a, E):
    s = Sala(a); t = tipo(a)
    if t in ("sala", "jantar"): sala(s, E)
    elif t == "cozinha": cozinha(s, E)
    elif t in ("suite", "quarto", "infantil", "bebe"): quarto(s, E, t)
    elif t in ("banheiro", "lavabo"): banheiro(s, E, t)
    elif t == "servico": s.encosta("lavanderia", [2.2, 1.8, 1.5], .6, **({"aereo": False} if s.jans else {})); s.encosta("armario_alto", [1.2, .9], .6)
    elif t == "closet": [s.encosta("closet_modulo", [3.0, 2.4, 2.0, 1.6, 1.2], .6, mat=E["marc"]) for _ in range(2)]; s.encosta("espelho_parede", None, .5)
    elif t == "escritorio": s.encosta("escrivaninha", [1.6, 1.3], .9, longe(s)); s.encosta("estante", [2.4, 1.6, 1.2], .6, mat=E["marc"]); s.solto("poltrona", folga=.35, rots=(0, 90, 180, -90)); canto(s)
    elif t == "gourmet": s.encosta("churrasqueira", None, .9, H=round(a.forro-a.z, 2)); s.encosta("bancada_cozinha", [2.4, 1.8, 1.4], .8, mat=E["marc"], pedra=E["pedra"], aereo=False); jantar(s, E); canto(s)
    elif t == "garagem":
        for _ in range(2): s.solto("automovel", folga=.35, rots=(0, 90), **({"pintura": "pintura_preta"} if s.itens else {}))
    elif t == "deposito": s.encosta("prateleiras", [2.0, 1.4, 1.0], .6)
    elif t in ("circulacao", "escada"):
        if t == "circulacao": s.encosta("aparador", [1.2], .85, P=.32, espelho_redondo=True)
        s.encosta("quadro_parede", [.8], 0)
    elif t == "varanda" and a.area > 2.5: s.solto("poltrona", folga=.12, rots=(0, 180), modelo="madeira"); s.solto("poltrona", folga=.12, rots=(0, 180), modelo="madeira"); canto(s, especie="palmeira")
    ORDEM = ("planta_vaso", "mesa_lateral", "poltrona", "aparador", "quadro_parede", "mesa_centro", "escrivaninha", "penteadeira", "armario_alto", "mesa_jantar", "torre_quente", "guarda_roupa", "painel_tv", "sofa")
    while True:                                      # ninguem fica preso: tira o movel menos importante que fecha o caminho
        R = [(q, resolve(q)) for q in s.itens]; P = [(pegada(r), r["alto"], q["peca"]) for q, r in R if not r["teto"]]; f = regras.presos(a, P, .30)
        if not f: break
        cand = [n for n in ORDEM if n in f[2]] or [n for n in ORDEM if n in [p[2] for p in P]]
        if not cand: break
        k = max(i for i, q in enumerate(s.itens) if q["peca"] == cand[0]); q = s.itens.pop(k); print(f"  {a.id}: tirei {q['peca']}, que fechava a passagem")
        if q["peca"] == "mesa_jantar": s.itens = [i for i in s.itens if i["peca"] != "pendente"]
    return s.itens

def externos():
    import externos as X
    out = []; ocup = []
    for w in X.PISCINAS:
        g = w["g"]; piso = unary_union([r["g"] for r in X.REGIOES if r["tipo"] in ("piso", "deck") and abs(float(r["z"](*r["g"].representative_point().coords[0]))-w["z"]) < .25]).buffer(.01, join_style=2); port = unary_union([Point(v.c).buffer(v.larg/2+.6) for v in VAOS if v.tipo in regras.PASSA] or [Polygon()]); cand = []
        x0, y0, x1, y1 = g.bounds
        for rot, f in ((180, lambda t: (x0+t, y1+.55, y1+.55+.975)), (0, lambda t: (x0+t, y0-.55, y0-.55-.975))):
            for t in np.arange(.5, x1-x0-1.6, .3):
                x, _, y = f(t); par = [box(x+i*1.3-.35, y-.975, x+i*1.3+.35, y+.975) for i in (0, 1)]
                if all(piso.contains(b) and not port.intersects(b) for b in par): cand.append((abs(t-(x1-x0)/2), rot, x, y))
        if cand:
            _, rot, x, y = min(cand); [out.append({"peca": "espreguicadeira", "x": round(float(x+i*1.3), 2), "y": round(float(y), 2), "rot": rot}) for i in (0, 1)]; out.append({"peca": "guarda_sol", "x": round(float(x+.65), 2), "y": round(float(y+(.75 if rot == 180 else -.75)), 2)})
    if not any(tipo(a) == "garagem" for a in AMB.values()):
        for q in K.CASA.get("externos", []):
            for v in q.get("vaos", []) if q["tipo"] == "muro" else []:
                if v.get("tipo") != "carro": continue
                for dy in (3.4, 3.1, 2.8):
                    b = box(v["em"][0]-.95, v["em"][1]+dy-2.25, v["em"][0]+.95, v["em"][1]+dy+2.25)
                    if any(r["tipo"] in ("piso", "rampa") and r["g"].buffer(.02).contains(b) for r in X.REGIOES): out.append({"peca": "automovel", "x": v["em"][0], "y": round(v["em"][1]+dy, 2), "rot": 0}); break
    return out

if __name__ == "__main__":
    ar = sys.argv[1:]; op = lambda n, d=None: ar[ar.index(n)+1] if n in ar else d; est = op("--estilo", "contemporaneo"); E = ESTILOS[est]; so = op("--so"); arq = os.path.join(K.PROJ, "decoracao.json"); D = dict(K.DEC)
    if D.get("moveis") and not so and "--sobrescreve" not in ar: sys.exit("decoracao.json ja tem moveis. Use --so <ambientes> para refazer alguns ou --sobrescreve para recomecar do zero.")
    alvo = [AMB[i] for i in so.split(",")] if so else list(AMB.values()); novos = []; vazios = []
    for a in alvo:
        m = mobilia(a, E); novos += m; print(f"{a.id:16s} {tipo(a):11s} {a.area:6.2f} m2  "+(", ".join(q["peca"] for q in m) or "-"))
        if not m: vazios.append(a.id)
    ids = {a.id for a in alvo}; antigos = [q for q in D.get("moveis", []) if q.get("amb") not in ids] if so else []
    if not so: ex = externos(); novos += ex; print("externos:", ", ".join(q["peca"] for q in ex) or "-")
    D.setdefault("estilo", est); D["acabamentos"] = {**E["acab"], **D.get("acabamentos", {})}; D["moveis"] = antigos+novos; D["cortinas"] = D.get("cortinas") or "auto"; D.setdefault("luz_ambientes", {"padrao": "auto"}); D.setdefault("jardim_automatico", True); D.setdefault("plantas", []); D.setdefault("paredes_destaque", [])
    am = D.setdefault("ambientes", {})
    for a in AMB.values():
        if tipo(a) in ("quarto", "suite", "infantil", "bebe", "closet") and "piso" not in a.q: am.setdefault(a.id, {}).setdefault("piso", E["quarto"])
    linha = lambda q: "    "+json.dumps(q, ensure_ascii=False); mv = D.pop("moveis"); txt = json.dumps(D, ensure_ascii=False, indent=2).rstrip()[:-1].rstrip()+',\n  "moveis": [\n'+",\n".join(map(linha, mv))+"\n  ]\n}\n"; json.loads(txt); open(arq, "w", encoding="utf-8").write(txt); print(f"{len(mv)} pecas em {arq}"+(f"; sem moveis: {', '.join(vazios)}" if vazios else ""))
