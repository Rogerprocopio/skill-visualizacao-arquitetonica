"""Levanta os fatos do imovel no modelo e prepara os textos: descricao, legendas, tour e falas da narracao.
uso: python modelo/descreve.py                 docs/fatos.md + rascunho de projeto/apresentacao.json (so se nao existir) + docs/descricao.md
     python modelo/descreve.py --sobrescreve   refaz o rascunho
     python modelo/descreve.py --confere       so confere: numeros citados que nao batem com o modelo, promessas sem base, falas longas demais
O rascunho e correto, mas burocratico. Reescreva apresentacao.json com as suas palavras depois de olhar as imagens, e rode de novo."""
import json, math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import casa as K
from casa import AMB, CASA, DEC, PAV, VAOS, acab
from moveis import resolve
from sugere import tipo
F = os.path.join(K.PROJ, "apresentacao.json"); DOCS = os.path.join(K.RAIZ, "docs"); os.makedirs(DOCS, exist_ok=True); APTO = K.APTO
U = "zero um dois três quatro cinco seis sete oito nove dez onze doze treze quatorze quinze dezesseis dezessete dezoito dezenove".split(); D_ = ". . vinte trinta quarenta cinquenta sessenta setenta oitenta noventa".split(); C_ = ". cento duzentos trezentos quatrocentos quinhentos seiscentos setecentos oitocentos novecentos".split()
def extenso(n, f=False):
    """inteiro por extenso, para a voz ler certo (f = feminino)"""
    n = int(round(n)); fem = {"um": "uma", "dois": "duas"}
    if n < 20: s = U[n]; return fem.get(s, s) if f else s
    if n < 100: return D_[n//10]+(" e "+extenso(n % 10, f) if n % 10 else "")
    if n == 100: return "cem"
    if n < 1000: s = C_[n//100]; s = s.replace("entos", "entas") if f and n >= 200 else s; return s+(" e "+extenso(n % 100, f) if n % 100 else "")
    r = n % 1000; return ("" if n < 2000 else extenso(n//1000, f)+" ")+"mil"+((" e " if r <= 100 or r % 100 == 0 else " ")+extenso(r, f) if r else "")
br = lambda v, c=2: f"{v:.{c}f}".replace(".", ","); junta = lambda L: ", ".join(L[:-1])+" e "+L[-1] if len(L) > 1 else L[0] if L else ""
FEM = ("sala", "cozinha", "suíte", "suite", "área", "varanda", "circulação", "escada", "garagem", "lavanderia", "despensa", "sacada", "copa", "churrasqueira", "piscina", "academia", "biblioteca", "adega", "entrada", "vista", "fachada"); fem = lambda n: n.lower().split()[0] in FEM
na = lambda n: ("Na " if fem(n) else "No ")+n[0].lower()+n[1:]
PECA = dict(cama_casal="cama de casal", cama_solteiro="cama de solteiro", ilha="ilha com banquetas", sofa="sofá", painel_tv="painel de TV", mesa_centro="mesa de centro", poltrona="poltrona", lareira="lareira", mesa_jantar="mesa de jantar para {lugares} pessoas", bancada_cozinha="bancada com armários", torre_quente="torre de fornos", refrigerador="refrigerador", estante="estante", cristaleira="cristaleira", aparador="aparador", cabeceira_ripada="cabeceira ripada", guarda_roupa="guarda-roupa", closet_modulo="closet", escrivaninha="escrivaninha", penteadeira="penteadeira", berco="berço", bancada_banho="bancada com espelho", box_banho="box de vidro", banheira="banheira", lavanderia="bancada de lavanderia", churrasqueira="churrasqueira", espreguicadeira="espreguiçadeira", prateleiras="prateleiras")
MATE = dict(porcelanato="porcelanato claro", piso_madeira="madeira", piso_banho="porcelanato bege", revest_banho="porcelanato bege", marmore="mármore claro", granito="granito preto", granito_veio="granito com veios", quartzo="quartzo", freijo="freijó", carvalho="carvalho", carvalho_claro="carvalho claro", nogueira="nogueira", telha_ceramica="telha cerâmica", telha_cer_clara="telha cerâmica clara", telha_cer_cinza="telha cinza", porc_externo="porcelanato externo", deck="deck de madeira", madeira_porta="madeira", aluminio="alumínio preto", aluminio_claro="alumínio natural", branco="pintura branca texturizada")
mt = lambda k: MATE.get(k, str(k).replace("_", " "))
ROSA = [(0, "norte"), (45, "nordeste"), (90, "leste"), (135, "sudeste"), (180, "sul"), (225, "sudoeste"), (270, "oeste"), (315, "noroeste")]
def face(n):
    """orientacao da normal n (bussola), a partir de casa.norte"""
    if "norte" not in CASA: return None
    b = (K.NORTE-math.degrees(math.atan2(n[1], n[0]))) % 360; return min(ROSA, key=lambda t: min(abs(b-t[0]), 360-abs(b-t[0])))[1]
NV = dict(janela="janela", basculante="basculante", fixo="janela fixa", maximar="janela maxim-ar", correr="porta de correr de vidro", porta_vidro="porta de vidro", porta="porta", portao="portão", vao="passagem aberta")

def fatos():
    out = dict(nome=CASA.get("nome", "Imóvel"), tipo="apartamento" if APTO else "casa", pavimentos=len(PAV), ambientes=[])
    for a in AMB.values():
        x0, y0, x1, y1 = a.poly.bounds; V = [v for v in a.pav.vaos if a in v.lado.values()]; ja = []; liga = []
        for v in V:
            o = v.lado[1] if v.lado[-1] is a else v.lado[-1]
            if o is not None and o is not a: liga.append(o.nome)
            if not a.externo and (v.fora or (o is not None and o.externo)) and v.tipo not in ("porta", "portao", "vao"): ja.append(dict(tipo=NV.get(v.tipo, v.tipo), larg=v.larg, alt=v.alt, face=face(v.n*(1 if v.lado[1] is not a else -1))))
        mv = [r for q in DEC.get("moveis", []) if q.get("amb") == a.id for r in [resolve(q)] if r["nome"] in PECA]; mv.sort(key=lambda r: list(PECA).index(r["nome"]))
        out["ambientes"].append(dict(id=a.id, nome=a.nome, tipo=tipo(a), pav=a.pav.nome, area=round(float(a.q.get("area_projeto", a.area)), 2), dim=[round(min(x1-x0, y1-y0), 2), round(max(x1-x0, y1-y0), 2)], pe=round(a.forro-a.z, 2), externo=a.externo, aberturas=ja, liga=sorted(set(liga)), piso=mt(acab("piso", a, "porcelanato")), moveis=list(dict.fromkeys(PECA[r["nome"]].format(lugares=extenso(r["op"].get("lugares", 6), True)) for r in mv))))
    A = out["ambientes"]; c = lambda *t: sum(q["tipo"] in t for q in A); out.update(suites=c("suite"), quartos=c("quarto", "infantil", "bebe"), banheiros=c("banheiro"), lavabos=c("lavabo"), vagas=sum(q["peca"] == "automovel" for q in DEC.get("moveis", [])), util=round(sum(q["area"] for q in A if not q["externo"]), 2), area_total=CASA.get("area_total"), lote=round(K.LOTE.area, 2) if K.LOTE is not None else None, lote_dim=[round(K.LOTE.bounds[2]-K.LOTE.bounds[0], 2), round(K.LOTE.bounds[3]-K.LOTE.bounds[1], 2)] if K.LOTE is not None else None)
    P = [q for q in CASA.get("externos", []) if q["tipo"] == "piscina"]; out["piscina"] = None
    if P: b = K.forma(P[0]).bounds; out["piscina"] = dict(dim=[round(max(b[2]-b[0], b[3]-b[1]), 2), round(min(b[2]-b[0], b[3]-b[1]), 2)], prof=P[0].get("prof"), prainha=bool(P[0].get("prainha")))
    out["cobertura"] = [dict(tipo=q.get("tipo"), mat=mt(q["mat"]) if q.get("mat") else None) for q in CASA.get("coberturas", [])]; e = next((v for v in VAOS if v.entrada and v.fora), None); out["frente"] = face(e.n*e.fora) if e is not None else None; out["fachada"] = mt(acab("fachada", None, "branco")); return out

def rascunho(f):
    A = f["ambientes"]; V = {v["id"]: v for v in json.load(open(os.path.join(K.PROJ, "vistas.json"), encoding="utf-8"))["vistas"]} if os.path.exists(os.path.join(K.PROJ, "vistas.json")) else {}; ar = f["area_total"] or f["util"]; dorm = f["suites"]+f["quartos"]; pavs = f"em {extenso(f['pavimentos'])} pavimentos" if f["pavimentos"] > 1 else "em um só pavimento"; prog = [t for t in (f"{extenso(f['suites'], True)} suíte{'s' if f['suites'] > 1 else ''}" if f["suites"] else None, f"{extenso(f['quartos'])} quarto{'s' if f['quartos'] > 1 else ''}" if f["quartos"] else None, "piscina" if f["piscina"] else None) if t]
    num = "construídos" if f["area_total"] else "de área útil"; resumo = f"{br(ar, 0)} m² {num} {pavs}"+(f", com {junta(prog)}" if prog else "")+"."; int_ = [q for q in A if not q["externo"]]; social = [q for q in int_ if q["tipo"] in ("sala", "jantar", "cozinha", "gourmet")]; intimo = [q for q in int_ if q["tipo"] in ("suite", "quarto", "infantil", "bebe")]
    def frase(q):
        lz = [w for w in q["aberturas"] if w["larg"] >= 1.2]; s = ""
        if q["moveis"]: s = junta(q["moveis"][:3]); s = s[0].upper()+s[1:]+"."
        if lz: w = max(lz, key=lambda w: w["larg"]); s += (" " if s else "")+f"{w['tipo'][0].upper()+w['tipo'][1:]} de {br(w['larg'])} m"+(f", voltada para {'o ' if w['face'] not in (None,) else ''}{w['face']}" if w["face"] else "")+"."
        return s or f"{br(q['area'])} m², piso em {q['piso']}."
    p1 = f"{'Apartamento' if APTO else 'Casa'} com {br(ar)} m² {num}, {pavs}"+(f", em lote de {br(f['lote_dim'][0])} × {br(f['lote_dim'][1])} m" if f["lote"] and not APTO else "")+"."+(f" A frente está voltada para o {f['frente']}." if f["frente"] else "")
    p2 = "A área social reúne "+junta([f"{q['nome'][0].lower()+q['nome'][1:]} ({br(q['area'])} m²)" for q in social])+"." if social else ""
    p3 = "A área íntima tem "+junta([f"{q['nome'][0].lower()+q['nome'][1:]} ({br(q['area'])} m²)" for q in intimo])+"." if intimo else ""
    p4 = (f"Do lado de fora, a piscina mede {br(f['piscina']['dim'][0])} × {br(f['piscina']['dim'][1])} m"+(" e tem prainha" if f["piscina"]["prainha"] else "")+".") if f["piscina"] else ""; pisos = list(dict.fromkeys(q["piso"] for q in int_)); p5 = f"Os pisos internos são em {junta(pisos)}. A fachada tem {f['fachada']}"+(f" e cobertura em {f['cobertura'][0]['mat']}" if f["cobertura"] and f["cobertura"][0]["mat"] else "")+"."
    tour = []; fora = [("fachada_34", "tarde", "+"), ("aerea", "dia", "-")] if not APTO else []; art = "ao" if APTO else "à"
    if "fachada_34" in V: tour.append(dict(id="abertura", fora="fachada_34", hora="tarde", titulo=f["nome"], texto=resumo, fala=f"Boas-vindas {art} {f['nome']}. São {extenso(ar)} metros quadrados {num}, {pavs}"+(f", com {junta(prog)}" if prog else "")+"."))
    if "aerea" in V and not APTO: tour.append(dict(id="implantacao", fora="aerea", hora="dia", sentido="-", titulo="Implantação", texto=f"Lote de {br(f['lote_dim'][0])} × {br(f['lote_dim'][1])} m" if f["lote"] else "", fala=f"Vista de cima, a construção ocupa um lote de {extenso(f['lote'])} metros quadrados." if f["lote"] else "Vista de cima, a casa aparece no conjunto do terreno."))
    ordem = ["sala", "jantar", "cozinha", "gourmet", "escritorio", "suite", "closet", "quarto", "infantil", "bebe", "banheiro", "varanda"]; vistos = {}
    for q in sorted([q for q in A if q["id"] in V and q["tipo"] in ordem], key=lambda q: ordem.index(q["tipo"])):
        vistos[q["tipo"]] = vistos.get(q["tipo"], 0)+1
        if vistos[q["tipo"]] > (2 if q["tipo"] == "quarto" else 1) or len(tour) >= 10: continue
        m = [("uma " if fem_m(t) else "um ")+t for t in q["moveis"][:3]]; nm = re.sub(r"\d+", lambda x: extenso(int(x.group())), na(q["nome"])); s = f"{nm}, são {extenso(q['area'])} metros quadrados" + (f", com {junta(m)}" if m else "")+"."
        w = max([w for w in q["aberturas"] if w["larg"] >= 1.6] or [None], key=lambda w: w["larg"] if w else 0); s += f" A luz entra por uma {w['tipo']}"+(f" voltada para o {w['face']}" if w["face"] else "")+"." if w and w["tipo"] != "basculante" else ""; tour.append(dict(id=q["id"], amb=q["id"], hora="dia", titulo=q["nome"], texto=f"{br(q['area'])} m²", fala=s))
    if "piscina" in V: tour.append(dict(id="piscina", fora="piscina", hora="tarde", titulo="Piscina", texto=f"{br(f['piscina']['dim'][0])} × {br(f['piscina']['dim'][1])} m", fala="Nos fundos, a piscina"+(" com prainha" if f["piscina"]["prainha"] else "")+" se abre para o jardim."))
    if "fachada" in V: tour.append(dict(id="encerramento", fora="fachada", hora="noite", titulo=f["nome"], texto="Explore no seu ritmo", fala="Agora, a visita é sua. Caminhe pelos ambientes, mude a hora do dia e observe cada detalhe."))
    loc = " ".join(t["fala"] for t in tour[:-1]) if tour else resumo
    return dict(nome=f["nome"], sobre="Visita 3D interativa", resumo=resumo, meta=f"Visita 3D: {resumo} Caminhe pelos ambientes, mude o horário do dia e assista ao tour narrado.", texto="\n".join(t for t in (p1, p2, p3, p4, p5) if t), diferenciais=[t for t in ("Piscina com prainha" if f["piscina"] and f["piscina"]["prainha"] else "Piscina" if f["piscina"] else None, *(f"{q['nome']} com {br(q['area'])} m²" for q in sorted(social, key=lambda q: -q["area"])[:1]), *("Suíte com varanda" for q in A if q["tipo"] == "suite" and any("aranda" in l for l in q["liga"]))) if t],
        ficha=[[a, b] for a, b in (("Área construída" if f["area_total"] else "Área útil", br(ar)+" m²"), ("Lote", f"{br(f['lote'])} m²" if f["lote"] and not APTO else None), ("Pavimentos", str(f["pavimentos"])), ("Quartos", (f"{dorm}, sendo {f['suites']} suíte{'s' if f['suites'] > 1 else ''}" if f["suites"] else str(dorm)) if dorm else None), ("Banheiros", str(f["banheiros"])+(f" e {f['lavabos']} lavabo{'s' if f['lavabos'] > 1 else ''}" if f["lavabos"] else "")), ("Piscina", f"{br(f['piscina']['dim'][0])} × {br(f['piscina']['dim'][1])} m" if f["piscina"] else None)) if b],
        ambientes={q["id"]: frase(q) for q in A}, tour=tour, locucao=loc)
fem_m = lambda t: t.split()[0] in ("poltrona", "mesa", "estante", "lareira", "cristaleira", "bancada", "ilha", "torre", "cama", "cabeceira", "escrivaninha", "penteadeira", "banheira", "churrasqueira", "espreguiçadeira", "prateleiras")

def confere(P, f):
    """numeros dos textos que nao existem no modelo, palavras de anuncio sem base e falas fora do tempo"""
    ok = {round(v, 2) for q in f["ambientes"] for v in (q["area"], *q["dim"], q["pe"], *(w[k] for w in q["aberturas"] for k in ("larg", "alt")))}|{round(v, 2) for v in (f["util"], f["area_total"], f["lote"], *(f["lote_dim"] or []), *(f["piscina"]["dim"] if f["piscina"] else []), f["piscina"]["prof"] if f["piscina"] else None) if v}; ok |= {round(v) for v in ok}|{math.floor(v) for v in ok}; A = []; T = {"resumo": P.get("resumo", ""), "texto": P.get("texto", ""), "locucao": P.get("locucao", ""), "meta": P.get("meta", ""), **{f"ambientes.{k}": v for k, v in P.get("ambientes", {}).items() if isinstance(v, str)}, **{f"tour.{t['id']}": t.get("texto", "")+" "+t.get("fala", "") for t in P.get("tour", [])}, **{f"ficha.{a}": b for a, b in P.get("ficha", [])}}; ex = {extenso(v, g): v for v in range(10, 1000) for g in (0, 1)}; certos = {extenso(v, g) for v in ok if v < 1000 for g in (0, 1)}
    for k, t in T.items():
        for n in re.findall(r"(\d{1,3}(?:\.\d{3})*(?:,\d+)?)\s*(?:m²|m\b|metros)", t):
            v = float(n.replace(".", "").replace(",", "."))
            if v not in ok: A.append(f"{k}: '{n}' nao corresponde a nenhuma medida do modelo")
        for n in re.findall(r"((?:[a-zç]+ e )*[a-zç]+) metros quadrados", t):
            w = n.split(" "); c = next((" ".join(w[i:]) for i in range(len(w)) if " ".join(w[i:]) in ex), None)
            if c and c not in certos: A.append(f"{k}: '{c} metros quadrados' nao corresponde a nenhuma area do modelo")
        for w in ("luxo", "exclusiv", "único", "melhor", "incrível", "sonho", "privilegiad", "garantid", "valoriza", "sustentáve", "inteligente", "vista para o mar", "alto padrão", "segurança 24"):
            if w in t.lower(): A.append(f"{k}: '{w}' e promessa ou adjetivo que o projeto nao comprova")
    for t in P.get("tour", []):
        n = len(t.get("fala", "").split())
        if n > 45: A.append(f"tour.{t['id']}: fala com {n} palavras (cerca de {n/2.4:.0f} s); prefira ate 40")
        if re.search(r"\d", t.get("fala", "")): A.append(f"tour.{t['id']}: escreva os numeros da fala por extenso")
    if len(P.get("texto", "")) < 400: A.append("texto: descricao curta (menos de 400 caracteres)")
    return A

def descricao(P, f):
    L = [f"# {P['nome']}", "", P["resumo"], "", *sum(([t, ""] for t in P["texto"].split("\n") if t), [])]
    if P.get("diferenciais"): L += ["## Diferenciais", "", *(f"- {d}" for d in P["diferenciais"]), ""]
    L += ["## Ficha", "", "| | |", "|---|---|", *(f"| {a} | {b} |" for a, b in P.get("ficha", [])), ""]
    for p in reversed(PAV): L += [f"## {p.nome}", "", "| Ambiente | Área | Dimensões | O que tem |", "|---|---|---|---|", *(f"| {q['nome']} | {br(q['area'])} m² | {br(q['dim'][0])} × {br(q['dim'][1])} m | {P.get('ambientes', {}).get(q['id']) or ''} |" for q in f["ambientes"] if q["pav"] == p.nome), ""]
    return "\n".join(L+["## O que é do projeto e o que é proposta", "", P.get("nota") or "Paredes, vãos, níveis e medidas seguem o projeto de arquitetura. Móveis, cores, plantas e iluminação são uma proposta de ambientação, salvo onde o projeto os especifica. As imagens são ilustrativas.", ""])

if __name__ == "__main__":
    f = fatos()
    if "--confere" not in sys.argv:
        novo = not os.path.exists(F) or "--sobrescreve" in sys.argv
        if novo: json.dump(rascunho(f), open(F, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("rascunho em projeto/apresentacao.json: reescreva com as suas palavras")
        open(os.path.join(DOCS, "fatos.md"), "w", encoding="utf-8").write("# Fatos do imóvel (gerado do modelo; use só o que está aqui nos textos)\n\n```json\n"+json.dumps(f, ensure_ascii=False, indent=1)+"\n```\n")
    P = json.load(open(F, encoding="utf-8")); A = confere(P, f); [print("AVISO", a) for a in A]
    if "--confere" not in sys.argv: open(os.path.join(DOCS, "descricao.md"), "w", encoding="utf-8").write(descricao(P, f)); print("docs/descricao.md e docs/fatos.md gravados")
    n = sum(len(t.get("fala", "")) for t in P.get("tour", [])); print(f"tour: {len(P.get('tour', []))} paradas, {n} caracteres de fala; locucao completa: {len(P.get('locucao', ''))} caracteres | {len(A)} aviso(s)")
