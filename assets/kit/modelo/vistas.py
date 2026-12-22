"""Escolhe os pontos de vista (como um fotografo de imoveis: camera nivelada, de um canto ou da porta, enquadrando o mobiliario principal) e grava projeto/vistas.json.
O arquivo pode ser editado a mão: vistas com "fixa": true sao mantidas quando o script roda de novo.
uso: python modelo/vistas.py [--so amb1,amb2]"""
import json, math, os, sys
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import casa as K
from casa import AMB, DEC, PAV, TERRENO, VAOS, polys
from moveis import pegada, resolve
from sugere import tipo
import regras

PESO = {"cama_casal": 3.2, "cama_solteiro": 2.6, "sofa": 3, "painel_tv": 2.2, "mesa_jantar": 3, "bancada_cozinha": 3.2, "ilha": 3, "bancada_banho": 2.6, "box_banho": 1.2, "vaso_sanitario": .5, "guarda_roupa": .9, "closet_modulo": 2, "poltrona": 1.2, "mesa_centro": 1, "lareira": 2, "escrivaninha": 1.3, "penteadeira": 1.2, "churrasqueira": 3, "lavanderia": 2.5, "estante": 1.6, "aparador": 1, "berco": 2.5, "banheira": 3, "automovel": 2.5, "cristaleira": 1.6, "planta_vaso": .5, "refrigerador": .8, "torre_quente": 1, "quadro_parede": .7, "tapete": 0, "toalheiro": 0}
FORA = {"varanda", "gourmet"}

def itens(a):
    out = []
    for q in DEC.get("moveis", []):
        if q.get("amb") != a.id: continue
        r = resolve(q)
        if not r["teto"]: out.append((pegada(r), r["alto"], PESO.get(q["peca"], .6), q["peca"]))
    return out

def fechos(p):
    """o que barra a vista: alvenaria menos os vaos"""
    return p.alv.difference(unary_union([v.planta for v in p.vaos])) if p.vaos else p.alv

def escolhe(a, n):
    I = itens(a); paredes = fechos(a.pav); alto = [g for g, h, *_ in I if h > 1.35]+[g.buffer(-.05) for g, _, m in regras.zonas(a) if m.startswith("folha")]; bar = unary_union([paredes, *alto]); perto = a.poly.buffer(6); linha = unary_union([g.boundary for g in polys(bar.intersection(perto))]) if polys(bar.intersection(perto)) else LineString(); shapely.prepare(linha); baixo = unary_union([g.buffer(.16) for g, h, *_ in I if h > .05]) if I else Polygon(); vz = a.pav.vazio
    ent = {f"passagem de {v.id}" for v in a.pav.vaos if v.entrada}; folhas = unary_union([g for g, _, m in regras.zonas(a) if m.startswith("folha") or m in ent]);   # a porta de entrada abre sozinha quando a camera chega perto
    livre = a.poly.buffer(-.32, join_style=2).difference(baixo).difference(vz.buffer(.2)).difference(folhas.buffer(.35)); P = []; x0, y0, x1, y1 = a.poly.bounds; ps = .22 if a.area < 12 else .35
    for x in np.arange(x0+.1, x1, ps):
        for y in np.arange(y0+.1, y1, ps):
            if livre.contains(Point(x, y)): P.append((x, y, 0))
    for v in a.pav.vaos:                                     # da porta para dentro
        for s in (1, -1):
            if v.lado[s] is a and v.tipo in ("porta", "vao", "correr", "porta_vidro") and not (v.fora and not a.externo and v.tipo == "porta"):
                c = v.c-v.n*s*(.12 if v.tipo == "vao" else .02); P.append((*c, -.15 if a.area < 8 else -.8))
    if not P: c = a.poly.representative_point(); P = [(c.x, c.y, 0)]
    if len(P) > 160: P = [P[i] for i in np.linspace(0, len(P)-1, 160).astype(int)]
    fov = 84 if a.area < 7 else 78 if a.area < 14 else 72; T = np.radians(np.arange(0, 360, 6)); C = []; jan = [v for v in a.pav.vaos if a in v.lado.values() and v.fora and v.tipo not in ("porta", "portao")]
    for x, y, b in P:
        o = Point(x, y); D = []
        for t in T: r = LineString([(x, y), (x+7*math.cos(t), y+7*math.sin(t))]).intersection(linha); D.append(7 if r.is_empty else o.distance(r))
        D = np.array(D); ve = []
        for g, h, w, nm in I:
            c = g.centroid; d = o.distance(c); s_ = LineString([(x, y), (c.x, c.y)]); tapa = s_.intersection(paredes).length+sum(s_.intersection(q).length for q in alto if q is not g)
            ve.append((math.atan2(c.y-y, c.x-x), w*(tapa < .05)*min(1, max(0, o.distance(g)-.25)/1.1)*min(1, 5.5/max(d, .1))**.5))
        for v in jan: d = math.dist((x, y), v.c); ve.append((math.atan2(v.c[1]-y, v.c[0]-x), .9*(LineString([(x, y), tuple(v.c)]).intersection(paredes).length < .05)*min(1, d/1.4)))
        for t in T:
            df = np.abs((T-t+np.pi) % (2*np.pi)-np.pi); m = df < math.radians(fov/2); mc = df < math.radians(fov*.28); f = lambda k: max(0, 1-(abs((k-t+math.pi) % (2*math.pi)-math.pi)/math.radians(fov/2*.95))**4)
            peso = [w*f(k) for k, w in ve]; C.append((sum(peso)+.30*min(4, D[m].mean())-2.2*max(0, 1.25-D[mc].min())-.9*max(0, .7-D[m].min())+b, x, y, t, peso))
    out = []; usado = np.zeros(len(C[0][4]))
    for _ in range(n):
        s = [c[0]-.8*float(np.minimum(c[4], usado).sum()) for c in C]; c = C[int(np.argmax(s))]; usado = np.maximum(usado, c[4]); z = a.z+(1.38 if a.area > 5 else 1.45)
        out.append(dict(pos=[round(float(c[1]), 2), round(float(c[2]), 2), round(z, 2)], alvo=[round(float(c[1]+3*math.cos(c[3])), 2), round(float(c[2]+3*math.sin(c[3])), 2), round(z-.04, 2)], fov=fov))
    return out

def fachadas():
    """vistas externas: frente, tres quartos, fundos e aerea, afastadas o bastante para caber o volume"""
    import externos as X
    x0, y0, x1, y1 = K.CHAO.bounds; alt = max([p.topo for p in PAV]+[PAV[-1].topo+1.2]); zc = (PAV[0].piso+alt)/2; mx, my = (x0+x1)/2, (y0+y1)/2; W, H = x1-x0, alt-PAV[0].piso; fov = 56; k = math.tan(math.radians(fov/2)); d = max(W*.62/k, H*.62/(k/1.5))+2; zt = float(TERRENO(mx, K.CAIXA[1])); out = []
    v = lambda i, n, p, a, f=fov: out.append(dict(id=i, nome=n, amb=None, pos=[round(float(t), 2) for t in p], alvo=[round(float(t), 2) for t in a], fov=f))
    v("fachada", "Fachada", (mx-W*.10, y0-d, max(zt+3.4, PAV[0].piso+H*.52)), (mx, y0, zc-.2)); v("fachada_34", "Fachada em perspectiva", (x0-W*.35, y0-d*.92, PAV[0].piso+H*.66), (mx+W*.08, y0+(y1-y0)*.25, zc-.3))
    lim = K.CAIXA[3]; w = X.PISCINAS[0] if X.PISCINAS else None
    if w: g = w["g"].bounds; v("piscina", "Piscina e fundos", (min(K.CAIXA[2]-.8, g[2]+1.8), max(lim-.9, g[3]+1.0), w["z"]+2.1), (mx-W*.12, y1, PAV[0].piso+H*.36), 72)
    elif lim-y1 > 3: v("fundos", "Fundos", (mx+W*.35, lim-.5, PAV[0].piso+2.2), (mx-W*.08, y1, PAV[0].piso+H*.42), 74)
    R = max(W, y1-y0); v("aerea", "Vista aérea", (mx-R*1.05, my-R*1.45, alt+R*.95), (mx, my, PAV[0].piso+1.0), 52); return out

if __name__ == "__main__":
    arq = os.path.join(K.PROJ, "vistas.json"); velho = json.load(open(arq, encoding="utf-8"))["vistas"] if os.path.exists(arq) else []; so = sys.argv[sys.argv.index("--so")+1].split(",") if "--so" in sys.argv else None
    fixas = {v["id"]: v for v in velho if v.get("fixa") or (so and v["id"].split("_2")[0] not in so and v.get("amb") not in so)}; novas = []
    if not K.APTO: novas += [v for v in fachadas()]
    for a in AMB.values():
        t = tipo(a)
        if t in ("deposito",) and a.area < 3: continue
        n = 2 if a.area > 20 and t in ("sala", "cozinha", "gourmet") else 1
        for i, v in enumerate(escolhe(a, n)): novas.append(dict(id=a.id+("_2" if i else ""), nome=a.nome, amb=a.id, **v))
    V = [fixas.get(v["id"], v) for v in novas]+[v for v in fixas.values() if v["id"] not in {n["id"] for n in novas}]
    open(arq, "w", encoding="utf-8").write('{"vistas": [\n'+",\n".join("  "+json.dumps(v, ensure_ascii=False) for v in V)+"\n]}\n"); print(f"{len(V)} vistas em {arq}")
