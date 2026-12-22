"""Capturas do modelo 3D (Cycles) em cada ponto de projeto/vistas.json: sao as referencias enviadas ao gerador de imagens e a base da comparacao.
Cada captura sai com um .json ao lado (camera e exposicao). uso: python modelo/capturas.py [ids...] [--rapido] [--modo dia|tarde] [--res 1536x1024] [--amostras 96]"""
import json, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, cv2, numpy as np
import cena_blender as CB
RAIZ = os.path.dirname(CB.AQUI); PROJ = os.environ.get("CASA_PROJETO", os.path.join(RAIZ, "projeto")); OUT = os.path.join(RAIZ, "render-ia", "capturas")

ar = sys.argv[1:]; op = lambda n, d: ar[ar.index(n)+1] if n in ar else d; rap = "--rapido" in ar; modo = op("--modo", "dia"); W, H = map(int, op("--res", "768x512" if rap else "1536x1024").split("x")); am = int(op("--amostras", 24 if rap else 96))
val = {ar[i+1] for i, x in enumerate(ar[:-1]) if x in ("--modo", "--res", "--amostras")}; ids = [x for x in ar if not x.startswith("--") and x not in val]
V = [v for v in json.load(open(os.path.join(PROJ, "vistas.json"), encoding="utf-8"))["vistas"] if not ids or v["id"] in ids]
if not V: sys.exit("nenhuma vista com esses ids")
os.makedirs(OUT, exist_ok=True); CB.limpa(); D = CB.carrega(); obs = CB.objetos(D); CB.mundo(modo, D, portais=True, luz=.3)
for (tp, *_), ob in obs.items(): ob.hide_render = tp == "I"
s = bpy.context.scene; med = os.path.join(CB.SAIDA, "_medida.hdr")
for v in V:
    t = time.time()
    CB.camera(v["pos"], v["alvo"], v.get("fov", 70), 144, 96); CB.gpu(); s.cycles.samples = 24; s.cycles.use_denoising = True; s.cycles.max_bounces = 6; s.cycles.transparent_max_bounces = 16; s.render.image_settings.file_format = "HDR"; s.render.filepath = med; bpy.ops.render.render(write_still=True)
    a = cv2.imread(med, -1)[..., ::-1] @ np.array([.2126, .7152, .0722]); L = float(np.exp(np.log(np.clip(a, 1e-3, np.percentile(a, 90))).mean())); alvo = .20 if v.get("amb") else .26; exp = v.get("exposicao", round(min(4.5, max(-2.5, math.log2(alvo/L))), 2))      # fotometria simples pela media geometrica
    CB.camera(v["pos"], v["alvo"], v.get("fov", 70), W, H); arq = os.path.join(OUT, v["id"]+".png"); CB.render(arq, am, exp)
    json.dump(dict(v, modo=modo, res=[W, H], exposicao=exp), open(arq[:-4]+".json", "w"), ensure_ascii=False); print(f"CAPTURA {v['id']:18s} exp {exp:+.2f}  {time.time()-t:.1f}s", flush=True)
