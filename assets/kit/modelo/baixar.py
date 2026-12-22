"""Lista os arquivos do acervo que faltam (texturas, modelos e ceus CC0 de polyhaven.com). uso: python modelo/baixar.py && curl -sL --parallel -A arch-viz-build/1.0 -K modelo/acervo/.lista"""
import json, os, sys, subprocess, concurrent.futures as cf
AQ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "acervo"); UA = "arch-viz-build/1.0"
TEX = {"teak_veneer":"dr","oak_veneer_01":"dr","american_walnut_veneer":"dr","laminate_floor_02":"dnr","synthetic_wood":"dnr","beige_wall_001":"n","plastered_wall_04":"dn",
 "concrete_wall_008":"dn","granite_tile":"d","concrete_tiles_02":"dnr","clean_asphalt":"dn","gravel_floor_02":"dn","leafy_grass":"dn","sparse_grass":"dn","forest_ground_04":"dn",
 "rough_linen":"dn","wool_boucle":"dn","leather_white":"n","long_white_tiles":"dn","marble_01":"d","smooth_concrete_floor":"dn","palm_tree_bark":"dn","brick_wall_04":"dn","rock_wall_12":"dn","stone_tiles_02":"dn","polar_fleece":"dn","curly_teddy_natural":"dn"}
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import acervo; MOD = list(acervo.ALVO)+["jacaranda_tree", "shrub_04"]
HDR = ["kloofendal_48d_partly_cloudy_puresky","belfast_sunset_puresky","qwantani_night_puresky"]
os.makedirs(AQ, exist_ok=True)
def api(i):
    p = f"{AQ}/.api_{i}.json"
    if not os.path.exists(p) or os.path.getsize(p) < 50:
        subprocess.run(["curl","-s","--max-time","25","--retry","2","-A",UA,"-o",p,f"https://api.polyhaven.com/files/{i}"])
    return json.load(open(p))
jobs = []
def tex(i, ks):
    f = api(i)
    for k in ks:
        nm = {"d":["Diffuse","diffuse","diff"],"n":["nor_gl"],"r":["Rough"]}[k]
        for n in nm:
            if n in f: jobs.append((f[n]["2k" if k!="r" else "1k"]["jpg"]["url"], f"{AQ}/tex/{i}_{k}.jpg")); break
        else: print("sem", i, k, list(f)[:12])
def mod(i):
    if "gltf" not in api(i): print("sem gltf:", i, list(api(i))); return
    g = api(i)["gltf"]["1k"]["gltf"]; jobs.append((g["url"], f"{AQ}/mod/{i}/{i}.gltf"))
    for n, v in g["include"].items(): jobs.append((v["url"], f"{AQ}/mod/{i}/{n}"))
def hdr(i): jobs.append((api(i)["hdri"]["2k"]["hdr"]["url"], f"{AQ}/hdri/{i}.hdr"))
with cf.ThreadPoolExecutor(6) as ex: list(ex.map(lambda a: a[0](*a[1:]), [(tex,i,k) for i,k in TEX.items()]+[(mod,i) for i in MOD]+[(hdr,i) for i in HDR]))
jobs.append(("https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/CarConcept/glTF-Binary/CarConcept.glb", f"{AQ}/mod/carro_conceito/carro_conceito.glb"))   # CC BY 4.0, Darmstadt Graphics Group / Khronos
jobs = [(u,p) for u,p in jobs if not (os.path.exists(p) and os.path.getsize(p) > 100)]
for u,p in jobs: os.makedirs(os.path.dirname(p), exist_ok=True)
open(f"{AQ}/.lista","w").write("\n".join(f'url = "{u}"\noutput = "{p}"' for u,p in jobs)); print(len(jobs), "arquivos")
