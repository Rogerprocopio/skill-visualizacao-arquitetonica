"""Pre-visualizacao no Cycles. uso: previa.py [modo=dia] [luz=0.5] nome cam=x,y,z alvo=x,y,z [fov=60] [ocultar=cob,ter,muro] [amostras=24] [exp=0] [orto=N] [res=WxH] -- nome2 ..."""
import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cena_blender as CB
f = lambda s: tuple(float(v) for v in s.split(","))
jobs, cur, modo, lz = [], [], "dia", None
for x in sys.argv[1:] + ["--"]:
    if x == "--":
        if cur: jobs.append(cur); cur = []
    elif x.startswith("modo="): modo = x[5:]
    elif x.startswith("luz="): lz = float(x[4:])   # luz artificial somada a do dia
    else: cur.append(x)
CB.limpa(); D = CB.carrega(); obs = CB.objetos(D); CB.mundo(modo, D, portais=lz is not None, luz=lz)
os.makedirs(os.path.join(CB.SAIDA, "previas"), exist_ok=True)
for j in jobs:
    a = dict(x.split("=", 1) for x in j[1:]); oc = set(a.get("ocultar", "").split(","))
    for (tp, at, cam), ob in obs.items(): ob.hide_render = cam in oc or tp == "I"
    W, H = map(int, a.get("res", "1000x640").split("x"))
    CB.camera(f(a["cam"]), f(a["alvo"]), float(a.get("fov", 60)), W, H, orto=float(a["orto"]) if "orto" in a else None)
    CB.render(os.path.join(CB.SAIDA, "previas", j[0] + ".png"), int(a.get("amostras", 24)), float(a.get("exp", 0)))
