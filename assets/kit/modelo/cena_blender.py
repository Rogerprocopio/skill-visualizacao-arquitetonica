"""Ponte cena.pkl -> Blender (usada por previa.py e assar.py)."""
import bpy, os, pickle, json, math
import numpy as np
from mathutils import Matrix, Vector
AQUI = os.path.dirname(os.path.abspath(__file__)); SAIDA = os.path.join(AQUI, "saida")
from mats import MAT

VIDROS = ("vidro", "vidro_box", "vidro_bronze", "vidro_carro")

def limpa():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def carrega(arq="cena.pkl"):
    D = pickle.load(open(os.path.join(SAIDA, arq), "rb"))
    for k, v in D.get("sol", {}).items(): SOL[k].update(az=v["az"], el=v["el"])
    return D

def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1,3,5)]
    return tuple(((x+.055)/1.055)**2.4 if x > .04045 else x/12.92 for x in c)

def material(nome, dif=False):
    """dif=True: apenas difuso (bake). Vidro sempre transparente para a luz passar."""
    k = nome + ("_d" if dif else "")
    if k in bpy.data.materials: return bpy.data.materials[k]
    if nome.startswith("ph:"): return material_ph(nome, k, dif)
    d = MAT.get(nome, {"cor": "#ff00ff"}); m = bpy.data.materials.new(k)
    if nome not in MAT: print("MATERIAL SEM DEFINICAO:", nome)
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial"); c = (*lin(d["cor"]), 1)
    if nome in VIDROS or nome == "agua":
        a = nt.nodes.new("ShaderNodeBsdfTransparent"); a.inputs[0].default_value = {"agua": (.75, .92, .94, 1), "vidro_bronze": (.60, .49, .38, 1), "vidro_carro": (.22, .25, .27, 1)}.get(nome, (.93, .95, .94, 1))
        if not dif:
            g = nt.nodes.new("ShaderNodeBsdfGlossy"); g.inputs["Roughness"].default_value = .02
            f = nt.nodes.new("ShaderNodeFresnel"); mx = nt.nodes.new("ShaderNodeMixShader")
            nt.links.new(f.outputs[0], mx.inputs[0]); nt.links.new(a.outputs[0], mx.inputs[1]); nt.links.new(g.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
        else: nt.links.new(a.outputs[0], out.inputs[0])
    elif "emi" in d:
        e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = c; e.inputs[1].default_value = 0.5 if dif else 4
        nt.links.new(e.outputs[0], out.inputs[0])
    else:
        b = nt.nodes.new("ShaderNodeBsdfDiffuse" if dif else "ShaderNodeBsdfPrincipled"); b.inputs[0].default_value = c; sh = b.outputs[0]
        if not dif: b.inputs["Roughness"].default_value = d.get("rug", .6); b.inputs["Metallic"].default_value = d.get("met", 0)
        if d.get("tex") and (not dif or d.get("alfa")):
            i = nt.nodes.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(os.path.join(SAIDA, "tex", d["tex"]+".png"), check_existing=True); mp = nt.nodes.new("ShaderNodeMapping"); tc = nt.nodes.new("ShaderNodeUVMap"); tc.uv_map = "UV"
            mp.inputs["Scale"].default_value = (1/d.get("esc", 1),)*3; nt.links.new(tc.outputs[0], mp.inputs[0]); nt.links.new(mp.outputs[0], i.inputs[0]); cr = i.outputs[0]
            if d.get("mul"):
                a_, b_ = lin(d["cor"]), lin(MAT[d["mul"]]["cor"]); ml = nt.nodes.new("ShaderNodeVectorMath"); ml.operation = "MULTIPLY"; ml.inputs[1].default_value = [p/q for p, q in zip(a_, b_)]; nt.links.new(cr, ml.inputs[0]); cr = ml.outputs[0]
            nt.links.new(cr, b.inputs[0])
            if d.get("alfa"):
                t = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader"); g = nt.nodes.new("ShaderNodeMath"); g.operation = "GREATER_THAN"; g.inputs[1].default_value = .4
                nt.links.new(i.outputs[1], g.inputs[0]); nt.links.new(g.outputs[0], mx.inputs[0]); nt.links.new(t.outputs[0], mx.inputs[1]); nt.links.new(sh, mx.inputs[2]); sh = mx.outputs[0]
        if "fino" in d:   # tecido fino: metade da luz atravessa
            t = nt.nodes.new("ShaderNodeBsdfTransparent"); tl = nt.nodes.new("ShaderNodeBsdfTranslucent"); tl.inputs[0].default_value = c; m1, m2 = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader"); m1.inputs[0].default_value = .5; m2.inputs[0].default_value = 1-d["fino"]
            nt.links.new(sh, m1.inputs[1]); nt.links.new(tl.outputs[0], m1.inputs[2]); nt.links.new(m1.outputs[0], m2.inputs[1]); nt.links.new(t.outputs[0], m2.inputs[2]); sh = m2.outputs[0]
        nt.links.new(sh, out.inputs[0])
    return m

_PH = None
def material_ph(nome, k, dif):
    """Materiais do acervo CC0: cor por textura (com recorte alfa)."""
    global _PH
    if _PH is None: _PH = pickle.load(open(os.path.join(AQUI, "acervo", "cache.pkl"), "rb"))["mats"]
    d = _PH[nome]; m = bpy.data.materials.new(k); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial")
    b = nt.nodes.new("ShaderNodeBsdfDiffuse" if dif else "ShaderNodeBsdfPrincipled"); sh = b.outputs[0]
    if d["d"]:
        i = nt.nodes.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(os.path.join(AQUI, "acervo", d["d"]), check_existing=True); nt.links.new(i.outputs[0], b.inputs[0])
        if d["alfa"] != "OPAQUE":
            t = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader"); g = nt.nodes.new("ShaderNodeMath"); g.operation = "GREATER_THAN"; g.inputs[1].default_value = .4
            nt.links.new(i.outputs[1], g.inputs[0]); nt.links.new(g.outputs[0], mx.inputs[0]); nt.links.new(t.outputs[0], mx.inputs[1]); nt.links.new(sh, mx.inputs[2]); sh = mx.outputs[0]
    elif d["fator"]: b.inputs[0].default_value = d["fator"]
    nt.links.new(sh, out.inputs[0]); return m

def malha_bl(nome, P, T, mats=None, midx=None, uvs=None):
    me = bpy.data.meshes.new(nome); nv, nt = len(P), len(T)
    me.vertices.add(nv); me.vertices.foreach_set("co", np.asarray(P, np.float32).ravel())
    me.loops.add(nt*3); me.loops.foreach_set("vertex_index", np.asarray(T, np.int32).ravel())
    me.polygons.add(nt); me.polygons.foreach_set("loop_start", np.arange(0, nt*3, 3, dtype=np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(nt, bool))
    for k, uv in (uvs or {}).items():
        l = me.uv_layers.new(name=k); l.data.foreach_set("uv", np.asarray(uv, np.float32)[np.asarray(T).ravel()].ravel())
    for m in mats or []: me.materials.append(m)
    if midx is not None: me.polygons.foreach_set("material_index", np.asarray(midx, np.int32))
    me.update(); me.validate()
    ob = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(ob); return ob

def junta_malhas(L):
    P, T, mi, UV, UV1, mats, off = [], [], [], [], [], [], 0
    for m in L:
        if m["mat"] not in mats: mats.append(m["mat"])
        P.append(m["P"]); T.append(m["T"]+off); mi.append(np.full(len(m["T"]), mats.index(m["mat"]))); UV.append(m["UV"])
        if m["UV1"] is not None: UV1.append(m["UV1"])
        off += len(m["P"])
    return np.concatenate(P), np.concatenate(T), np.concatenate(mi), np.concatenate(UV), (np.concatenate(UV1) if UV1 else None), mats

def objetos(D, ocultar=(), dif=False):
    obs = {}
    grupos = {}
    for m in D["malhas"]:
        if m["camada"] in ocultar: continue
        grupos.setdefault((m["tipo"], m["atlas"], m["camada"]), []).append(m)
    for k, L in grupos.items():
        P, T, mi, UV, UV1, mats = junta_malhas(L)
        ob = malha_bl("_".join(str(x) for x in k), P, T, [material(x, dif) for x in mats], mi, {"UV": UV, **({"LM": UV1} if UV1 is not None else {})})
        if k[0] == "E": ob.visible_shadow = False; ob.visible_diffuse = False
        if k[2] == "muro" and dif: ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = ob.visible_transmission = False   # muro opcional: recebe luz, mas nao faz sombra
        obs[k] = ob
    for n, partes in D.get("prototipos", {}).items():   # arvores: malha compartilhada
        P, T, mi, UV, _, mats = junta_malhas([dict(mat=mt, P=m.P, T=m.T, UV=m.UV, UV1=None) for mt, m in partes]); pr = malha_bl(n, P, T, [material(x, dif) for x in mats], mi, {"UV": UV}); pr.hide_render = True; obs[("I", n, "ext")] = pr; k = 0
        for t, pos, e in D["instancias"]:
            if t == n: o = bpy.data.objects.new(f"{n}_{k}", pr.data); bpy.context.scene.collection.objects.link(o); o.location = pos; o.scale = (e, e, e); k += 1
    return obs

COR = {"quente": (1, .76, .52), "neutra": (1, .86, .70), "agua": (.58, .88, 1.0), "fria": (.75, .87, 1), "brasa": (1, .35, .10)}
def luzes(D, ganho=1.0):
    for i, l in enumerate(D["luzes"]):
        tp = l["tipo"]
        d = bpy.data.lights.new(f"luz{i}", {"area": "AREA", "spot": "SPOT", "ponto": "POINT"}[tp])
        d.color = COR[l.get("cor", "quente")]; d.energy = l["pot"]*ganho
        if tp == "area":
            d.shape = "RECTANGLE"; d.size, d.size_y = l["tam"]
        else:
            d.shadow_soft_size = l.get("raio", .04)
            if tp == "spot": d.spot_size = math.radians(l.get("ang", 80)); d.spot_blend = l.get("mist", .6)
        o = bpy.data.objects.new(f"luz{i}", d); bpy.context.scene.collection.objects.link(o); o.location = l["pos"]
        v = Vector(l.get("dire", (0,0,-1))).normalized()
        if tp != "area": o.rotation_euler = v.to_track_quat("-Z", "Y").to_euler()
        else:   # tam = medidas ao longo de (x, y) do mundo; o eixo para onde a luz aponta e trocado por z
            g = math.radians(l.get("giro", 0)); w = Matrix.Rotation(-g, 3, "Z") @ v; i = max(range(3), key=lambda k: abs(w[k])); ex = Vector((0, 0, 1)) if i == 0 else Vector((math.cos(g), math.sin(g), 0)); z_ = -v; x_ = (ex-z_*ex.dot(z_)).normalized(); y_ = z_.cross(x_); o.rotation_euler = Matrix((x_, y_, z_)).transposed().to_euler()

# sol: azimute no plano xy do modelo (graus a partir de +x, anti-horario) e elevacao
SOL = {"dia": dict(az=-38, el=50, forca=4.2, cor=(1, .93, .84), ang=.6), "tarde": dict(az=66, el=11, forca=2.4, cor=(1, .56, .27), ang=1.0)}    # az/el vem do projeto (norte), via carrega()
CEU = {"dia": dict(hdr="kloofendal_48d_partly_cloudy_puresky", sol=214.1, media=1.0, teto=5.0), "tarde": dict(hdr="belfast_sunset_puresky", sol=217.6, media=.50, teto=6.0)}

def ceu_img(modo):
    """Mapa do ceu (equiretangular, linear, sol removido) girado para o azimute do modelo; metade inferior = solo."""
    import cv2
    c = CEU[modo]; a = cv2.imread(os.path.join(AQUI, "acervo", "hdri", c["hdr"]+".hdr"), -1)[..., 2::-1].astype(np.float32); a = cv2.resize(a, (512, 256), interpolation=cv2.INTER_AREA)
    L = a @ np.array([.2126, .7152, .0722], np.float32); a = a*np.minimum(1, c["teto"]/np.maximum(L, 1e-6))[..., None]; H = 128; w = np.cos(np.linspace(-np.pi/2, np.pi/2, 256))[:, None, None]
    a *= c["media"]/((a[:H]*w[:H]).sum((0, 1))/(w[:H].sum()*512)).mean(); hz = a[H-10:H-2].mean((0, 1)); solo = np.array([.55, .60, .42], np.float32)*hz*.35; a[H:] = solo
    return a

def mundo(modo, D, portais=False, luz=None):
    """modo: dia | tarde (so luz natural), art (so luz artificial) ou noite (previa: artificial + ceu azul)."""
    w = bpy.data.worlds.new("W"); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputWorld"); bg = nt.nodes.new("ShaderNodeBackground"); nt.links.new(bg.outputs[0], out.inputs[0])
    if modo in SOL:
        s, c = SOL[modo], CEU[modo]; a = ceu_img(modo); im = bpy.data.images.new("ceu_"+modo, a.shape[1], a.shape[0], float_buffer=True, is_data=True); im.pixels.foreach_set(np.dstack([a[::-1], np.ones(a.shape[:2], np.float32)]).astype(np.float32).ravel())
        e = nt.nodes.new("ShaderNodeTexEnvironment"); e.image = im; mp = nt.nodes.new("ShaderNodeMapping"); tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Generated"], mp.inputs[0]); nt.links.new(mp.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], bg.inputs[0])
        phi = 180-c["sol"]   # Cycles: u = .5 - azimute/2pi; gira para o sol do hdri coincidir com a lampada
        mp.inputs["Rotation"].default_value = (0, 0, math.radians(phi-s["az"]))
        d = bpy.data.lights.new("sol", "SUN"); d.energy = s["forca"]; d.color = s["cor"]; d.angle = math.radians(s["ang"])
        o = bpy.data.objects.new("sol", d); bpy.context.scene.collection.objects.link(o); az, el = math.radians(s["az"]), math.radians(s["el"])
        o.rotation_euler = Vector((math.cos(az)*math.cos(el), math.sin(az)*math.cos(el), math.sin(el))).to_track_quat("Z", "Y").to_euler()
        w.cycles.sampling_method = "MANUAL"; w.cycles.sample_map_resolution = 256
    else: bg.inputs[0].default_value = (.10, .16, .32, 1); bg.inputs[1].default_value = .06 if modo == "noite" else 0
    if portais and modo in SOL:
        for i, (c, z, n, w, h) in enumerate(D.get("portais", [])):      # centro em planta, cota do centro, normal para dentro, largura, altura
            d = bpy.data.lights.new(f"portal{i}", "AREA"); d.shape = "RECTANGLE"; d.cycles.is_portal = True; o = bpy.data.objects.new(f"portal{i}", d); bpy.context.scene.collection.objects.link(o)
            o.location = (c[0]+n[0]*.02, c[1]+n[1]*.02, z); d.size, d.size_y = w, h; o.rotation_euler = Vector((n[0], n[1], 0)).to_track_quat("-Z", "Y").to_euler()
    if modo in ("art", "noite") or luz: luzes(D, luz or 1.0)

def camera(cam, alvo, fov, W, H, orto=None):
    c = bpy.data.cameras.new("cam"); o = bpy.data.objects.new("cam", c); bpy.context.scene.collection.objects.link(o)
    o.location = cam; o.rotation_euler = (Vector(alvo)-Vector(cam)).to_track_quat("-Z", "Y").to_euler()
    c.angle = math.radians(fov); c.clip_end = 500; c.clip_start = .05
    if orto: c.type = "ORTHO"; c.ortho_scale = orto
    s = bpy.context.scene; s.camera = o; s.render.resolution_x, s.render.resolution_y = W, H

def gpu():
    """usa a melhor placa disponivel (Metal, OptiX, CUDA, HIP, oneAPI); sem placa, processador"""
    s = bpy.context.scene; s.render.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences
    for t in ([os.environ["CYCLES"]] if os.environ.get("CYCLES") else ["METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"]):
        try: p.compute_device_type = t
        except TypeError: continue
        p.get_devices(); ds = [d for d in p.devices if d.type == t]
        if ds:
            for d in p.devices: d.use = d.type == t
            s.cycles.device = "GPU"; return t
    s.cycles.device = "CPU"; return "CPU"

def render(arq, n, exp=0):
    gpu(); s = bpy.context.scene; s.cycles.samples = n; s.cycles.use_denoising = True; s.cycles.max_bounces = 6; s.cycles.transparent_max_bounces = 16
    s.view_settings.view_transform = "AgX"; s.view_settings.exposure = exp; s.render.filepath = arq; s.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
