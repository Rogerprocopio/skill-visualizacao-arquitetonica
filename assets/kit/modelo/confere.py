"""Compara cada imagem de IA com o projeto: sobrepoe os contornos da arquitetura (paredes, vaos, escadas, telhado), mede se coincidem e se a camera andou.
uso: python modelo/confere.py [ids...]   entrada: render-ia/capturas + render-ia/imagens (mesmo nome)   saida: render-ia/conferencia/<id>.jpg e resultado.json
A medida serve para achar suspeitas; quem decide e o olho: abra as folhas e procure janela, porta, parede, degrau ou viga que mudou, sumiu ou apareceu."""
import glob, json, os, sys
import cv2, numpy as np
import raios as R
W, H = 420, 280; ids = [x for x in sys.argv[1:] if not x.startswith("--")]; OUT = os.path.join(R.RIA, "conferencia"); os.makedirs(OUT, exist_ok=True)
def acha(i): return next((f for e in ("png", "jpg", "jpeg", "webp") for f in glob.glob(os.path.join(R.RIA, "imagens", f"{i}.{e}"))), None)
def bordas(a):
    """contornos da foto, com limiar relativo ao contraste local"""
    g = cv2.GaussianBlur(cv2.cvtColor(cv2.resize(a, (W*2, H*2), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2LAB)[..., 0], (0, 0), 1.3).astype(np.float32); m = cv2.GaussianBlur(g, (0, 0), 14); s = np.sqrt(cv2.GaussianBlur((g-m)**2, (0, 0), 14))+5; n = np.clip((g-m)/s*42+128, 0, 255).astype(np.uint8); e = cv2.Canny(n, 40, 95, L2gradient=True)
    return cv2.distanceTransform((cv2.dilate(e, np.ones((2, 2), np.uint8))[::2, ::2] == 0).astype(np.uint8), cv2.DIST_L2, 5)
def nota(dt, P, tol=2.6): x, y = np.round(P).astype(int).T; k = (x >= 0) & (x < W) & (y >= 0) & (y < H); return float((dt[y[k], x[k]] < tol).mean()) if k.sum() > 50 else 0.0
def corta(a):
    """mesma proporcao da captura (o gerador as vezes devolve outra)"""
    h, w = a.shape[:2]; r = w/h
    if abs(r/1.5-1) < .02: return a, None
    if r > 1.5: q = int(h*1.5); x = (w-q)//2; return a[:, x:x+q], f"proporcao {r:.2f} (cortada nas laterais)"
    q = int(w/1.5); y = (h-q)//2; return a[y:y+q], f"proporcao {r:.2f} (cortada em cima e embaixo)"
def vaos(v, Za):
    """portas e janelas do projeto visiveis nesta vista, com a caixa na imagem"""
    import casa as K
    out = []
    for q in K.VAOS:
        p = [R.projeta(v, [*(q.c+q.u*s*q.larg/2), z]) for s in (-1, 1) for z in (q.z0, q.z1)]; c = R.projeta(v, [*q.c, (q.z0+q.z1)/2])
        if None in p or not c: continue
        x0, x1 = min(t[0] for t in p)*W, max(t[0] for t in p)*W; y0, y1 = min(t[1] for t in p)*H, max(t[1] for t in p)*H; a, b, d, e = max(x0, 0), max(y0, 0), min(x1, W-1), min(y1, H-1)
        if d <= a or e <= b or (d-a)*(e-b) < .55*(x1-x0)*(y1-y0) or (d-a)*(e-b) < 90: continue
        n = sum(Za[int(b+(e-b)*g), int(a+(d-a)*f)] > c[2]-q.esp-.35 for f in (.2, .5, .8) for g in (.2, .5, .8))
        if n >= 6: out.append((q.id, (a, b, d, e)))
    return out
def main():
    V = [v for v in R.vistas() if (not ids or v["id"] in ids) and acha(v["id"])]
    if not V: sys.exit("nenhuma imagem em render-ia/imagens com o nome de uma vista")
    full, arq = R.completa(), R.arquitetura(); f = os.path.join(OUT, "resultado.json"); res = json.load(open(f)) if os.path.exists(f) else {}
    for v in V:
        cap = cv2.imread(os.path.join(R.RIA, "capturas", v["id"]+".png")); ia, aviso = corta(cv2.imread(acha(v["id"])))
        if cap is None: print(v["id"], "sem captura"); continue
        cj = os.path.join(R.RIA, "capturas", v["id"]+".json"); v = {**v, **{k: q for k, q in json.load(open(cj)).items() if k in ("pos", "alvo", "fov")}}      # a camera com que a captura foi feita
        Z = full.ve(v, W, H)[1]; Ia, Za, Na = arq.ve(v, W, H); e = R.contornos(Ia, Za, Na) & (np.abs(Z-Za) < .03+.01*Za) & (Za < 60); P = np.argwhere(e)[:, ::-1].astype(float)
        dc, di = bordas(cap), bordas(ia); P = P[dc[P[:, 1].astype(int), P[:, 0].astype(int)] < 2.6]      # so contornos que a propria captura mostra
        if len(P) < 60: res[v["id"]] = dict(situacao="olhar", motivo="poucos contornos de arquitetura nesta vista"); print(f"{v['id']:18s} OLHAR   poucos contornos"); continue
        base = float(np.mean([nota(di, P+d) for d in ([31, 0], [-31, 0], [0, 23], [0, -23], [27, 19], [-27, -19])])); n0 = nota(di, P); rel = (n0-base)/max(1-base, .05); c = np.array([W/2, H/2]); best = (n0, 1, 0, 0)
        for s in (.90, .94, .97, 1, 1.03, 1.06, 1.10):
            for dx in range(-24, 25, 4):
                for dy in range(-20, 21, 4):
                    n = nota(di, (P-c)*s+c+[dx, dy]); best = max(best, (n-.0006*(abs(dx)+abs(dy)), s, dx, dy))
        mexeu = best[0] > n0+.06 and (abs(best[1]-1) > .02 or abs(best[2])+abs(best[3]) > 5); ruins, marca = [], []; bom = di[P[:, 1].astype(int), P[:, 0].astype(int)] < 2.6; q = np.floor(P/[W/6, H/4]).astype(int)
        for i in range(6):
            for j in range(4):
                m = (q[:, 0] == i) & (q[:, 1] == j)
                if m.sum() >= 28 and bom[m].mean() < min(.42, .62*bom.mean()+.08): ruins.append((i, j, float(bom[m].mean())))
        sumiu = []
        for q, (x0, y0, x1, y1) in vaos(v, Za):                 # cada porta e janela que aparece inteira ou quase
            m = (P[:, 0] > x0-4) & (P[:, 0] < x1+4) & (P[:, 1] > y0-4) & (P[:, 1] < y1+4)
            if m.sum() >= 24 and bom[m].mean() < .50: sumiu.append(q); marca.append((x0, y0, x1, y1))
        sit = "mudou" if rel < .30 or mexeu else "olhar" if rel < .55 or ruins or sumiu or aviso else "igual"; mot = [t for t in (f"camera deslocada: escala {best[1]:.2f}, {best[2]/W*100:+.0f}% x, {best[3]/H*100:+.0f}% y" if mexeu else None, aviso, f"conferir vao {', '.join(sumiu)}" if sumiu else None, f"{len(ruins)} regiao(oes) em que os contornos nao batem" if ruins else None) if t]
        res[v["id"]] = dict(situacao=sit, coincidencia=round(rel, 2), motivo="; ".join(mot), decisao=res.get(v["id"], {}).get("decisao"))
        A, B = (cv2.resize(x, (W*2, H*2), interpolation=cv2.INTER_AREA) for x in (cap, ia)); S = (B*.55).astype(np.uint8)
        for (x, y), ok in zip(P.astype(int), bom): cv2.circle(S, (x*2+1, y*2+1), 1, (90, 230, 90) if ok else (60, 60, 255), -1)
        for i, j, _ in ruins: cv2.rectangle(S, (int(i*W/3)+2, int(j*H/2)+2), (int((i+1)*W/3)-3, int((j+1)*H/2)-3), (40, 170, 255), 2)
        for x0, y0, x1, y1 in marca: cv2.rectangle(S, (int(x0*2), int(y0*2)), (int(x1*2), int(y1*2)), (255, 90, 220), 2)
        for im, t in ((A, "modelo 3D"), (B, "imagem de IA"), (S, f"{sit.upper()}  {rel*100:.0f}%")): cv2.rectangle(im, (0, 0), (235, 26), (0, 0, 0), -1); cv2.putText(im, t, (8, 19), cv2.FONT_HERSHEY_SIMPLEX, .55, (255, 255, 255), 1, cv2.LINE_AA)
        cv2.imwrite(os.path.join(OUT, v["id"]+".jpg"), np.hstack([A, B, S]), [cv2.IMWRITE_JPEG_QUALITY, 88]); print(f"{v['id']:18s} {sit.upper():7s} coincidencia {rel*100:3.0f}%  {res[v['id']]['motivo']}", flush=True)
    json.dump(res, open(f, "w"), ensure_ascii=False, indent=1); print("abra as folhas em render-ia/conferencia e registre a decisao: python modelo/confere.py --aprova id1,id2 | --recusa id1")
if __name__ != "__main__": pass
elif "--aprova" in sys.argv or "--recusa" in sys.argv:
    f = os.path.join(OUT, "resultado.json"); res = json.load(open(f)) if os.path.exists(f) else {}
    for k in ("aprova", "recusa"):
        if "--"+k in sys.argv:
            for i in sys.argv[sys.argv.index("--"+k)+1].split(","): res.setdefault(i, {})["decisao"] = k+"da"
    json.dump(res, open(f, "w"), ensure_ascii=False, indent=1); print({i: q.get("decisao") for i, q in res.items()})
else: main()
