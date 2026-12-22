"""Le nas imagens de IA aprovadas a cor de cada material do modelo e propoe ajustes. So muda cor de acabamento e movel, nunca geometria.
uso: python modelo/refina.py [--todas]            mostra as propostas (render-ia/refino.jpg e refino.json)
     python modelo/refina.py --aplica todos | --aplica parede,piso_madeira   grava em projeto/materiais.json
Como: para cada material, compara a cor na imagem de IA com a da captura do mesmo ponto de vista e desconta a diferenca geral de exposicao e tom entre as duas."""
import json, os, sys
import cv2, numpy as np
import raios as R
from mats import MAT
W, H = 360, 240; F = os.path.join(R.RIA, "refino.json"); l2s = lambda x: np.where(x > .0031308, 1.055*np.power(np.maximum(x, 1e-9), 1/2.4)-.055, x*12.92); s2l = lambda x: np.where(x > .04045, ((x+.055)/1.055)**2.4, x/12.92); hx = lambda c: "#"+"".join(f"{int(round(float(v)*255)):02x}" for v in np.clip(l2s(np.array(c)), 0, 1)); lin = lambda h: s2l(np.array([int(h[i:i+2], 16)/255 for i in (1, 3, 5)]))
lab = lambda c: cv2.cvtColor(np.float32(l2s(np.array(c)))[None, None], cv2.COLOR_RGB2LAB)[0, 0]
if "--aplica" in sys.argv:
    q = sys.argv[sys.argv.index("--aplica")+1]; J = json.load(open(F)); f = os.path.join(R.PROJ, "materiais.json"); P = json.load(open(f)) if os.path.exists(f) else {}; L = [k for k in J if q == "todos" and J[k]["proposta"] or k in q.split(",")]
    for k in L: P.setdefault(k, {})["cor"] = J[k]["para"]
    json.dump(P, open(f, "w"), ensure_ascii=False, indent=1); print(len(L), "materiais em projeto/materiais.json:", ", ".join(L), "\nagora rode: fluxo.py modelo; fluxo.py luz (a luz rebatida muda com a cor); fluxo.py web"); sys.exit()
from confere import acha, corta
f = os.path.join(R.RIA, "conferencia", "resultado.json"); D = json.load(open(f)) if os.path.exists(f) else {}; V = [v for v in R.vistas() if acha(v["id"]) and ("--todas" in sys.argv or D.get(v["id"], {}).get("decisao") == "aprovada")]
if not V: sys.exit("nenhuma imagem aprovada. Confira primeiro (confere.py) e registre com --aprova; --todas usa todas.")
M = R.completa(); S = {}
for v in V:
    I, Z, _ = M.ve(v, W, H); le = lambda a: s2l(cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA)[..., ::-1].astype(np.float32)/255.); a, b = le(cv2.imread(os.path.join(R.RIA, "capturas", v["id"]+".png"))), le(corta(cv2.imread(acha(v["id"])))[0]); L = []
    for i, k in enumerate(M.mats):
        d = MAT.get(k)
        if not d or "emi" in d or d.get("met", 0) > .5 or k.startswith(("ph:", "vidro", "agua", "espelho", "led", "corte", "globo", "vizinho", "asfalto", "campo", "calcada")): continue
        m = cv2.erode((I == i).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0; n = int(m.sum())
        if n < 150: continue
        ca, cb = np.median(a[m], 0), np.median(b[m], 0)
        if ca.max() > .93 or cb.max() > .97 or ca.max() < .008: continue
        L.append((k, n, np.maximum(cb, .003)/np.maximum(ca, .003)))
    if len(L) < 3: continue
    r = np.log(np.array([q[2] for q in L])); w = np.sqrt([q[1] for q in L]); g = np.array([np.interp(.5, np.cumsum(w[o])/w.sum(), r[o, c]) for c in range(3) for o in [np.argsort(r[:, c])]])    # mediana ponderada = exposicao e tom gerais
    for (k, n, _), q in zip(L, r): S.setdefault(k, []).append((n, q-g, v["id"]))
J = {}
for k, L in S.items():
    n = np.array([q[0] for q in L], float); r = np.array([q[1] for q in L]); m = (r*n[:, None]).sum(0)/n.sum(); esp = float(np.sqrt((((r-m)**2).mean(1)*n).sum()/n.sum())); de = lin(MAT[k]["cor"]); pa = np.clip(de*np.exp(np.clip(m*.85, -1.1, 1.1)), .008, .82); dE = float(np.linalg.norm(lab(pa)-lab(de)))
    J[k] = dict(de=MAT[k]["cor"], para=hx(pa), diferenca=round(dE, 1), pontos=int(n.sum()), vistas=[q[2] for q in L], dispersao=round(esp, 2), proposta=bool(dE > 5 and esp < .45 and n.sum() > 400))
J = dict(sorted(J.items(), key=lambda t: (-t[1]["proposta"], -t[1]["diferenca"]))); json.dump(J, open(F, "w"), ensure_ascii=False, indent=1); T = list(J.items())[:36]; im = np.full((34*len(T)+10, 760, 3), 245, np.uint8)
for i, (k, q) in enumerate(T):
    y = 8+i*34
    for x, c in ((10, q["de"]), (90, q["para"])): cv2.rectangle(im, (x, y), (x+74, y+28), [int(c[j:j+2], 16) for j in (5, 3, 1)], -1)
    cv2.putText(im, f"{k}  {q['de']} > {q['para']}  dif {q['diferenca']:.0f}  {'PROPOSTA' if q['proposta'] else 'manter'}", (176, y+19), cv2.FONT_HERSHEY_SIMPLEX, .48, (20, 20, 20), 1, cv2.LINE_AA)
    if q["proposta"]: print(f"  {k:20s} {q['de']} -> {q['para']}  diferenca {q['diferenca']:.0f}  em {', '.join(q['vistas'])}")
cv2.imwrite(os.path.join(R.RIA, "refino.jpg"), im); print(sum(q["proposta"] for q in J.values()), "propostas de cor; veja render-ia/refino.jpg. O que nao e cor (modelo de movel, textura, luminaria, planta) sai da sua leitura das imagens.")
