"""Confere projeto/*.json antes de construir: areas contra o quadro do projeto, paredes, vaos, escadas, moveis, trava da arquitetura e dados pessoais.
uso: python modelo/valida.py [--arq]   ERRO impede de seguir; AVISO pede uma decisao (registre em casa.json > "divergencias" o que foi adotado e por que)."""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); E, A, I = [], [], []
try: import casa as K
except Exception as e: sys.exit(f"ERRO ao ler projeto/casa.json: {type(e).__name__}: {e}")
import numpy as np
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from casa import AMB, CASA, DEC, PAV, VAOS, polys
if not PAV: sys.exit("ERRO: casa.json sem pavimentos")
DV = json.dumps(CASA.get("divergencias", []), ensure_ascii=False); sabida = lambda k: f'"{k}"' in DV or k in DV
CH = {"nome", "tipo", "andar", "norte", "hemisferio", "lote", "terreno", "laje_cobertura", "pavimentos", "paredes", "pilares", "divisas", "vazios", "ambientes", "vaos", "escadas", "guardas", "coberturas", "externos", "muros", "entorno", "notas", "divergencias", "lugares", "pav_externo", "externo_ia", "vizinhos", "calcada", "rua", "vigas", "area_total"}
for k in set(CASA)-CH: A.append(f"casa.json: chave desconhecida '{k}' (erro de digitacao?)")
# areas
tot = 0
for a in AMB.values():
    tot += 0 if a.externo else a.area; q = a.q.get("area_projeto")
    if q:
        d = a.area-q
        if abs(d) > max(.10, .01*q): (I if sabida(a.id) else A).append(f"area de {a.id}: modelo {a.area:.2f} m2, projeto {q:.2f} m2 ({d:+.2f}){' - divergencia registrada' if sabida(a.id) else ''}")
    if min(a.poly.bounds[2]-a.poly.bounds[0], a.poly.bounds[3]-a.poly.bounds[1]) < .6: A.append(f"{a.id}: menos de 60 cm em uma direcao")
sem = [a.id for a in AMB.values() if not a.q.get("area_projeto") and not a.externo]
if sem: I.append("sem area_projeto para conferir: "+", ".join(sem))
for p in PAV:
    L = p.ambs
    for i, a in enumerate(L):
        for b in L[i+1:]:
            s = a.poly.intersection(b.poly).area
            if s > .02: E.append(f"{a.id} e {b.id} se sobrepoem em {s:.2f} m2 (falta uma divisa ou parede)")
    for c in p.celas:
        s = c.difference(unary_union([a.poly for a in L]+[p.vazio])).area if L else c.area
        if s > .4: r = c.representative_point(); A.append(f"{p.id}: espaco fechado de {s:.2f} m2 sem nome perto de ({r.x:.1f}, {r.y:.1f})")
    if p.i and not any(q.get("para") == p.id for q in CASA.get("escadas", [])) and not CASA.get("elevador"): A.append(f"nenhuma escada chega a '{p.id}'")
    if p.i:
        fora = p.cheio.difference(PAV[p.i-1].cheio.buffer(.05)).area
        if fora > .5: I.append(f"{p.id}: {fora:.1f} m2 em balanco sobre o andar de baixo (confira nos cortes)")
if K.LOTE is not None and not K.APTO:
    f = K.CHAO.difference(K.LOTE.buffer(.02)).area
    if f > .05: E.append(f"{f:.2f} m2 da construcao fora do lote")
if CASA.get("area_total") and abs(sum(p.contorno.area for p in PAV)-CASA["area_total"]) > .03*CASA["area_total"]: A.append(f"area construida: modelo {sum(p.contorno.area for p in PAV):.2f} m2, projeto {CASA['area_total']:.2f} m2 (veja se varandas e beirais contam no quadro)")
# vaos
for v in VAOS:
    r = LineString([v.c-v.u*(v.larg/2-.01), v.c+v.u*(v.larg/2-.01)]); f = r.difference(v.pav.alv.buffer(.01)).length
    if f > .03: E.append(f"vao {v.id}: {f:.2f} m da largura fica fora da parede")
    if v.z1 > v.pav.teto+.01 and not (v.amb and v.amb.duplo): E.append(f"vao {v.id}: topo {v.z1:.2f} acima do teto {v.pav.teto:.2f}")
    if v.tipo == "porta" and v.larg < .6: A.append(f"porta {v.id} com {v.larg:.2f} m")
    if v.tipo not in ("porta", "vao", "correr", "porta_vidro", "portao") and v.fora == 0 and v.lado[1] is not v.lado[-1]: I.append(f"janela {v.id} entre {v.lado[1].id} e {v.lado[-1].id}")
    if v.lado[1] is None and v.lado[-1] is None: A.append(f"vao {v.id} nao encosta em nenhum ambiente")
    for w in VAOS:
        if w is not v and w.id > v.id and w.pav is v.pav and v.planta.intersection(w.planta).area > .01 and min(v.z1, w.z1) > max(v.z0, w.z0): E.append(f"vaos {v.id} e {w.id} se cruzam")
for a in AMB.values():
    if not a.externo and not a.escada and not any(a in v.lado.values() for v in a.pav.vaos) and not any(a.poly.distance(b.poly) < .03 for b in a.pav.ambs if b is not a): E.append(f"{a.id}: ambiente sem porta nem passagem")
if not any(v.entrada for v in VAOS): A.append('nenhum vao marcado com "entrada": true')
# escadas
try:
    from arquitetura import ESCADAS
    for q in ESCADAS:
        n = sum(l["n"] for l in q["lances"]); esp = (q["z1"]-q["z0"])/max(n, 1); pis = min(l["pisada"] for l in q["lances"])
        if not .14 <= esp <= .195: A.append(f"escada: {n} espelhos de {esp*100:.1f} cm (confira a contagem no projeto)")
        if pis < .24: A.append(f"escada: pisada de {pis*100:.1f} cm (confira no projeto)")
        nm = q["q"].get("id", "escada"); a, b = q["a"], q["b"]; baixo = unary_union([w.planta for w in a.vaos]) if a and a.vaos else Point(0, 0).buffer(1e-6)
        for l in q["lances"]:                       # passa por parede? tem altura livre embaixo da laje de cima?
            faixa = LineString([l["p"], l["p"]+l["u"]*l["comp"]]).buffer(l["larg"]/2-.03, cap_style=2)
            if a and faixa.intersection(a.alv).difference(baixo).area > .03: c = faixa.intersection(a.alv).representative_point(); E.append(f"{nm}: um lance atravessa parede de '{a.id}' perto de ({c.x:.2f}, {c.y:.2f})")
            if a and b and b.i == a.i+1:
                ruim = [l["p"]+l["u"]*l["pisada"]*(j-.5) for j in range(1, l["n"]) if a.teto-(l["z"]+j*q["e"]) < 1.9]; F_ = [x for x in ruim if b.cheio.contains(Point(x)) and not b.vazio.buffer(.02).contains(Point(x))]
                if F_: E.append(f"{nm}: a laje de '{b.id}' cobre {len(F_)} degrau(s) com menos de 1,90 m de altura livre, perto de ({F_[0][0]:.2f}, {F_[0][1]:.2f}): falta ou esta curto o vazio em '{b.id}'")
        for l, k, pv, nome in ((q["lances"][0], -1, a, "pe"), (q["lances"][-1], 1, b, "chegada")):      # espaco para entrar e sair da escada
            if not pv or l is None: continue
            o = l["p"]+l["u"]*(l["comp"] if k > 0 else 0); r = LineString([o, o+l["u"]*k*1.2]).intersection(pv.alv); liv = Point(o).distance(r) if not r.is_empty else 1.2
            if liv < min(.8, l["larg"]): A.append(f"{nm}: so {liv:.2f} m livres entre {'o ' if nome == 'pe' else 'a '}{nome} da escada e a parede em '{pv.id}'")
        if b and q["lances"]:
            l = q["lances"][-1]; fim = l["p"]+l["u"]*(l["comp"]+.45)
            if not b.contorno.buffer(.02).contains(Point(fim)): A.append(f"{nm}: a chegada em '{b.id}' cai fora do piso, perto de ({fim[0]:.2f}, {fim[1]:.2f})")
except K.Erro as e: E.append(str(e))
# moveis
if "--arq" not in sys.argv and DEC.get("moveis"):
    import regras
    from mats import MAT
    from moveis import pegada, resolve
    Z = {}; R_ = []
    for i, q in enumerate(DEC["moveis"]):
        try: r = resolve(q); f = pegada(r)
        except Exception as e: E.append(f"movel {i} ({q.get('peca')} em {q.get('amb')}): {e}"); continue
        for k, v in q.items():
            if k.startswith("mat") and isinstance(v, str) and not v.startswith("ph:") and v not in MAT: E.append(f"{q['peca']} em {q.get('amb')}: material desconhecido '{v}'")
        if r["a"] is None: continue
        a = r["a"]; Z.setdefault(a.id, regras.zonas(a)); A += [f"{q['peca']} em {a.id}: {m}" for m in regras.problemas(a, r, f, Z[a.id])]
        for o, g in R_:
            if o["a"] is a and not r["teto"] and not o["teto"] and min(r["alto"], o["alto"]) > .05 and max(r["z"], o["z"]) < min(r["z"]+r["H"], o["z"]+o["H"]) and "planta_vaso" not in (r["nome"], o["nome"]):
                s = f.intersection(g).area
                if s > .06*min(f.area, g.area) and s > .015: A.append(f"{q['peca']} e {o['nome']} se cruzam em {a.id} ({s:.2f} m2)")
        R_.append((r, f))
    for a in AMB.values():
        t = regras.presos(a, [(f, r["alto"], r["nome"]) for r, f in R_ if r["a"] is a and not r["teto"]])
        if t: A.append(f"{a.nome}: os moveis nao deixam ir de {t[0]} ate {t[1]}"+(f"; sem {' ou sem '.join(dict.fromkeys(t[2]))} da para passar" if t[2] else "; mais de um movel no caminho"))
t = K.confere_trava()
if t is False: E.append("a arquitetura mudou depois de aprovada: desfaca ou registre a autorizacao com trava.py --autoriza")
elif t is None: I.append("arquitetura ainda nao travada (trava.py --congela depois da aprovacao)")
import privacidade
for f, k, v in privacidade.pasta(K.PROJ): E.append(f"dado pessoal em projeto/{f}: {k}")
for n, L in (("ERRO ", E), ("AVISO", A), ("info ", I)): [print(n, x) for x in L]
print(f"{len(PAV)} pavimento(s), {len(AMB)} ambientes, {tot:.2f} m2 uteis, {len(VAOS)} vaos, {len(DEC.get('moveis', []))} pecas | {len(E)} erro(s), {len(A)} aviso(s)"); sys.exit(1 if E else 0)
