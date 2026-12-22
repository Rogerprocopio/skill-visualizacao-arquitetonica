"""O que ha no desenho: unidade, layers, blocos, desenhos (plantas, cortes, fachadas) com suas janelas, ambientes, quadros. Separa os dados pessoais do carimbo.
uso: python ferramentas/inventario.py [arquivo.dxf]   Grava dados/inventario.md, dados/textos.csv e sugere dados/privado.txt (nenhum deles e publicado)."""
import collections, csv, os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "modelo"))
import cad, privacidade
from inventario_re import AMB, AREA
D = cad.desenho(sys.argv[1] if len(sys.argv) > 1 else None); k, pq = cad.escala(D); L = []; diz = lambda t="": (print(t), L.append(t))
UN = {0: "sem unidade", 1: "polegadas", 4: "milimetros", 5: "centimetros", 6: "metros"}; diz(f"# Inventario do desenho\n\nVersao {D['versao']}; cabecalho diz {UN.get(D['insunits'], D['insunits'])}; pelo desenho, 1 m = {k} unidade(s) ({pq}). {len(D['segs'])} linhas, {len(D['textos'])} textos, {len(D['blocos'])} blocos, {D['falhas']} entidades ilegiveis. Layouts: {', '.join(D['layouts'])}")
# ---- ilhas: conjuntos de linhas afastados uns dos outros = cada desenho da prancha
P = np.concatenate([q[0] for q in D["segs"]])/k; m = np.median(P, 0); ok = (np.abs(P-m) < 2000).all(1); P = P[ok]; c0 = P.min(0); cel = 1.0; G = set(map(tuple, np.floor((P-c0)/cel).astype(int)))
G = set(); LONGA = 30       # molduras de prancha, divisas e ruas (trechos retos de mais de 30 m) ligariam um desenho ao outro: ficam de fora
for q in D["segs"]:
    a = q[0]/k
    if len(a) > 40 or (np.abs(a-m) > 2000).any(): continue
    for p, r in zip(a[:-1], a[1:]):
        if np.linalg.norm(r-p) > LONGA: continue
        n = int(np.linalg.norm(r-p)/cel)+1; G |= set(map(tuple, np.floor((p+(r-p)*np.linspace(0, 1, n+1)[:, None]-c0)/cel).astype(int)))
def ilhas(G, viz):
    vis = set(); IL = []
    for g in G:
        if g in vis: continue
        f = [g]; vis.add(g); c = []
        while f:
            x, y = f.pop(); c.append((x, y))
            for i in range(-viz, viz+1):
                for j in range(-viz, viz+1):
                    h = (x+i, y+j)
                    if h in G and h not in vis: vis.add(h); f.append(h)
        c = np.array(c); a, b = c.min(0)*cel+c0, (c.max(0)+1)*cel+c0
        if max(b-a) > 3: IL.append([*a, *b])
    return IL
IL = ilhas(G, 2)
T = [(x/k, y/k, h/k, r, s, l, t) for x, y, h, r, s, l, t in D["textos"] if s]; TIT = re.compile(r"PLANTA|CORTE|FACHADA|ELEVA|COBERTURA|IMPLANTA|SITUA|LOCA[ÇC]|DETALHE|PAVIMENTO|T[ÉE]RREO|SUBSOLO|SUPERIOR|LAYOUT|QUADRO|SECTION|FLOOR|PLAN\b", re.I)
diz("\n## Desenhos encontrados (janelas em metros, para plota.py e esboca.py)\n")
for a in sorted(IL, key=lambda q: -(q[2]-q[0])*(q[3]-q[1]))[:40]:
    t = sorted([(h, s) for x, y, h, r, s, l, _ in T if a[0]-2 < x < a[2]+2 and a[1]-4 < y < a[3]+2 and TIT.search(s) and len(s) < 90], reverse=True); n = sum(a[0] < x < a[2] and a[1] < y < a[3] for x, y, *_ in T); (t or min(a[2]-a[0], a[3]-a[1]) > 2) and diz(f"- {a[0]:.1f},{a[1]:.1f},{a[2]:.1f},{a[3]:.1f}  ({a[2]-a[0]:.1f} x {a[3]-a[1]:.1f} m, {n} textos)  {' | '.join(s for _, s in t[:3]) or 'sem titulo'}")
diz("\n## Titulos (texto, altura da letra, posicao): o desenho costuma estar logo acima do titulo\n")
for h, x, y, s in sorted(((h, x, y, s) for x, y, h, r, s, l, _ in T if TIT.search(s) and len(s) < 90), reverse=True)[:40]: diz(f"- {s}  (letra {h:.2f}; {x:.1f}, {y:.1f})")
diz("\n## Ambientes (nome, area escrita perto, posicao)\n"); ar = [(x, y, float(AREA.search(s).group(1).replace(",", "."))) for x, y, h, r, s, *_ in T if AREA.search(s)]
for x, y, h, r, s, l, _ in T:
    if AMB.search(s) and len(s) < 60 and not TIT.search(s): d = sorted((((x-a)**2+(y-b)**2)**.5, v) for a, b, v in ar); diz(f"- {s}: {f'{d[0][1]:.2f} m2' if d and d[0][0] < 1.6 else 'sem area'}  ({x:.2f}, {y:.2f})")
diz("\n## Layers\n"); by = collections.defaultdict(dict)
for (l, t), n in D["cont"].items(): by[l][t] = n
for l in sorted(by, key=lambda q: -sum(by[q].values()))[:60]: diz(f"- `{l}`: {', '.join(f'{t} {n}' for t, n in sorted(by[l].items(), key=lambda q: -q[1])[:5])}")
diz("\n## Textos que costumam decidir duvidas\n")
for x, y, h, r, s, l, _ in T:
    if re.search(r"P[ÉE][ -]?DIREITO|\bPD\b|N[ÍI]VEL|INCLINA|i ?=|TELHA|LAJE|PEITORIL|PROF|GUARDA|REVEST|PISO|ESCALA|[ÁA]REA (TOTAL|CONSTR|DO TERR|PERME)|TAXA|COEF|NORTE", s, re.I) and len(s) < 160: diz(f"- {s}  ({x:.1f}, {y:.1f})")
os.makedirs(cad.DADOS, exist_ok=True); csv.writer(open(os.path.join(cad.DADOS, "textos.csv"), "w", newline="", encoding="utf-8")).writerows([["x_m", "y_m", "altura_m", "rot", "texto", "layer", "origem"], *[[round(q, 3) if isinstance(q, float) else q for q in t] for t in T]])
# ---- dados pessoais: vao para dados/privado.txt, nunca para os textos publicos
S = []
for *_, s, l, t in [(q[4], q[5], q[6]) for q in T]:
    S += [v for _, v in privacidade.examina(s)]
    r = re.search(r"(?:PROPRIET[ÁA]RI[OA]|CLIENTE|OWNER|AUTOR(?:A)?(?: DO PROJETO)?|RESP(?:ONS[ÁA]VEL|\.)?(?: T[ÉE]C(?:NICO|\.)?)?|ARQUITET[OA]|ENGENHEIR[OA]|ENDERE[ÇC]O|LOCAL|OBRA|LOTEAMENTO|CONDOM[ÍI]NIO)\s*[:\-]\s*(.{4,90})", s, re.I)
    if r: v = re.split(r"\s{2,}|\s+(?:CPF|CREA|CAU|TEL|FONE|CEP)\b| - CEP", r.group(1))[0].strip(" .,-"); S.append(v); S += [w for w in re.split(r"[,;]", v) if len(w.strip()) > 5]; S += [w for w in re.findall(r"\b[A-ZÀ-Ú][a-zà-ú]{4,}\b", v) if w.lower() not in ("arquiteto", "arquiteta", "engenheiro", "engenheira", "bairro", "jardim", "avenida", "condominio", "residencial", "exemplo")] if re.match(r"PROP|CLI|OWN|AUT|RESP|ARQ|ENG", r.group(0), re.I) else []
S = list(dict.fromkeys(x.strip() for x in S if len(x.strip()) > 3)); f = privacidade.LISTA; ja = open(f, encoding="utf-8").read() if os.path.exists(f) else "# Um termo por linha. Nada daqui pode aparecer no que for publicado. Confira o carimbo e acrescente nomes que faltem.\n"; novos = [x for x in S if x not in ja]; open(f, "w", encoding="utf-8").write(ja+"".join(x+"\n" for x in novos))
print(f"\n{len(novos)} possiveis dados pessoais guardados em dados/privado.txt (confira o carimbo na imagem: nomes soltos podem escapar)")
T_ = privacidade.termos(); open(os.path.join(cad.DADOS, "inventario.md"), "w", encoding="utf-8").write("\n".join(L)+"\n")
