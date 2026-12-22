"""Bake de iluminacao global (Cycles/Metal). uso: assar.py [am=64] dia:A0 dia:V art:A1 ...   alvos: A0..A4 (lightmaps), V (vertices), I (arvores)
Grava modelo/saida/bake/<modo>_<alvo>.npy (float32, linear, unidade E/pi)."""
import os, sys, time
import bpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cena_blender as CB
BK = os.path.join(CB.SAIDA, "bake"); os.makedirs(BK, exist_ok=True)
FOLHA = lambda m: CB.MAT.get(m, {}).get("folha", False) or (m.startswith("ph:") and any(k in m for k in ("leaves", "fern", "calathea", "anthurium", "periwinkle", "potted_plant_04", "shrub")))
def DUAS(m):
    """tecidos: 1 = fino (a luz atravessa, media dos lados), 2 = opaco visto pelos dois lados (vale o lado mais claro), 0 = demais"""
    return 1 if "fino" in CB.MAT.get(m, {}) else 2 if m in ("cortina", "palhinha", "lona_clara") or m.startswith("roupa") else 0

def config(n):
    CB.gpu(); s = bpy.context.scene; c = s.cycles; c.samples = n; c.use_adaptive_sampling = False; c.use_denoising = False
    c.max_bounces = 7; c.diffuse_bounces = 7; c.transparent_max_bounces = 24; c.sample_clamp_indirect = 6; c.sample_clamp_direct = 0; c.use_light_tree = True; c.caustics_reflective = c.caustics_refractive = False; c.blur_glossy = 1; s.render.use_persistent_data = True

def no_img(im):
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        n = m.node_tree.nodes.get("alvo") or m.node_tree.nodes.new("ShaderNodeTexImage"); n.name = "alvo"; n.image = im; m.node_tree.nodes.active = n
        for x in m.node_tree.nodes: x.select = x == n

def assa_atlas(obs, at, L=int(os.environ.get("ATLAS", 2048))):
    alvo = [o for k, o in obs.items() if k[0] == "L" and k[1] == at]
    im = bpy.data.images.new("bk", L, L, float_buffer=True, is_data=True, alpha=True); im.pixels.foreach_set(np.zeros(L*L*4, np.float32)); no_img(im)
    bpy.ops.object.select_all(action="DESELECT")
    for o in alvo: o.select_set(True); o.data.uv_layers.active = o.data.uv_layers["LM"]
    bpy.context.view_layer.objects.active = alvo[0]
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, target="IMAGE_TEXTURES", save_mode="INTERNAL", margin=0, use_clear=True, uv_layer="LM")
    a = np.empty(L*L*4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(L, L, 4)

def malha_amostra(nome, P, N, T, folha):
    """Um microtriangulo por vertice, recuado para dentro das faces vizinhas: 3 amostras/vertice sem vazamento nas quinas."""
    nv = len(P); C = P[T].mean(1); soma = np.zeros((nv, 3)); cont = np.zeros(nv); nf = np.cross(P[T[:, 1]]-P[T[:, 0]], P[T[:, 2]]-P[T[:, 0]]); ar = np.linalg.norm(nf, axis=1)+1e-12
    # centro das faces cuja normal concorda com a do vertice
    for k in range(3): np.add.at(soma, T[:, k], C*ar[:, None]); np.add.at(cont, T[:, k], ar)
    q = soma/np.maximum(cont, 1e-12)[:, None]; q[cont < 1e-11] = P[cont < 1e-11]; ruim = np.linalg.norm(N, axis=1) < .1; N = np.where(ruim[:, None], [0, 0, 1.], N); N = N/np.linalg.norm(N, axis=1, keepdims=True)
    s = np.where(folha & (N[:, 2] < 0), -1., 1.)[:, None]; Ng = N*s; d = q-P; d -= Ng*(d*Ng).sum(1, keepdims=True); c = P+d*.30; Nf = Ng+np.where(folha, .55, 0)[:, None]*np.array([0, 0, 1.]); Nf /= np.linalg.norm(Nf, axis=1, keepdims=True)
    a = np.cross(Ng, np.where(np.abs(Ng[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]])); a /= np.linalg.norm(a, axis=1, keepdims=True); b = np.cross(Ng, a); l = np.linalg.norm(d, axis=1); r = np.clip(l*.28, 2e-4, .012)[:, None]; o = c+Ng*np.clip(l*.05, 4e-4, .0025)[:, None]
    Q = np.stack([o+a*r, o-a*r*.5+b*r*.866, o-a*r*.5-b*r*.866], 1).reshape(-1, 3); TT = np.arange(nv*3).reshape(-1, 3); ob = CB.malha_bl(nome, Q, TT); me = ob.data; me.normals_split_custom_set_from_vertices(np.repeat(Nf, 3, 0).tolist() if False else np.repeat(Nf, 3, 0)); at = me.color_attributes.new("E", "FLOAT_COLOR", "CORNER"); me.color_attributes.active_color = at
    m = bpy.data.materials.new("am"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); ou = nt.nodes.new("ShaderNodeOutputMaterial"); df = nt.nodes.new("ShaderNodeBsdfDiffuse"); nt.links.new(df.outputs[0], ou.inputs[0]); me.materials.append(m)
    for k in ("camera", "diffuse", "glossy", "transmission", "volume_scatter", "shadow"): setattr(ob, "visible_"+k, False)
    return ob

def assa_vertices(ob):
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, target="VERTEX_COLORS", use_clear=True)
    d = ob.data.color_attributes["E"].data; a = np.empty(len(d)*4, np.float32); d.foreach_get("color", a); return a.reshape(-1, 3, 4)[..., :3].mean(1)

def alisa(E, P, N, T, it=2):
    """Suavizacao guiada por normal ao longo das arestas (reduz ruido das amostras)."""
    _, inv = np.unique(np.round(np.concatenate([P*2e3, N*4], 1)).astype(np.int64), axis=0, return_inverse=True); inv = inv.ravel(); n = inv.max()+1; w = np.bincount(inv, minlength=n); G = np.stack([np.bincount(inv, E[:, c], n) for c in range(3)], 1)/w[:, None]; Nn = np.zeros((n, 3)); Nn[inv] = N
    e = inv[np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])]; k = np.clip((Nn[e[:, 0]]*Nn[e[:, 1]]).sum(1), 0, 1)**8*.5; L = np.log(G+1e-4)
    for _ in range(it):
        S = L.copy(); W = np.ones(n)
        for a, b in ((0, 1), (1, 0)):
            pe = k*np.exp(-np.abs(L[e[:, a]]-L[e[:, b]]).mean(1)*1.2); W += np.bincount(e[:, a], pe, n)
            for c in range(3): S[:, c] += np.bincount(e[:, a], pe*L[e[:, b], c], n)
        L = S/W[:, None]
    return (np.exp(L)-1e-4)[inv].astype(np.float32)

if __name__ == "__main__":
    am = 64; jobs = []
    for x in sys.argv[1:]:
        if x.startswith("am="): am = int(x[3:])
        else: q = x.split(":"); jobs.append((q[0], q[1], int(q[2]) if len(q) > 2 else am))
    por = {}
    for m, a, n in jobs: por.setdefault(m, []).append((a, n))
    for modo, L in por.items():
        CB.limpa(); D = CB.carrega("cena_bake.pkl");   # copia congelada: cena.pkl pode mudar durante o bake
        t0 = time.time(); obs = CB.objetos(D, dif=True)
        int_ = [q for q in L if q[0] in ("A0", "A1", "A4", "V")]; ext = [q for q in L if q[0] in ("A2", "A3", "I")]
        for grupo, port in ((int_, True), (ext, False)):
            grupo = [q for q in grupo if (q[0][0] != "A" or any(k[0] == "L" and k[1] == q[0] for k in obs)) and (q[0] != "I" or D["prototipos"])]
            if not grupo: continue
            for o in [o for o in bpy.data.objects if o.type == "LIGHT"]: bpy.data.objects.remove(o)
            CB.mundo(modo, D, portais=port)
            for a, n in grupo:
                config(n); t = time.time()
                if a[0] == "A": r = assa_atlas(obs, a)
                elif a == "V":
                    M = [m for m in D["malhas"] if m["tipo"] == "V"]; P = np.concatenate([m["P"] for m in M]); N = np.concatenate([m["N"] for m in M]); f = np.concatenate([np.full(len(m["P"]), FOLHA(m["mat"])) for m in M]); o = 0; T = []
                    for m in M: T.append(m["T"]+o); o += len(m["P"])
                    T = np.concatenate(T); ob = malha_amostra("amostra", P, N, T, f); r = assa_vertices(ob); bpy.data.objects.remove(ob); np.save(f"{BK}/{modo}_V_bruto.npy", r); fi = np.concatenate([np.full(len(m["P"]), DUAS(m["mat"])) for m in M])
                    if fi.any():
                        q = (fi[T] > 0).all(1); u, iv = np.unique(T[q], return_inverse=True); ob = malha_amostra("verso", P[u], -N[u], iv.reshape(-1, 3), f[u]); w = assa_vertices(ob); bpy.data.objects.remove(ob)
                        x = r[u]; L_ = lambda e: e.mean(1, keepdims=True); mx = np.where(L_(x) > L_(w), x, w); r[u] = np.where(fi[u][:, None] == 1, .55*x+.45*w, .8*mx+.1*(x+w))
                    r = alisa(r, P, N, T)
                else:   # prototipos de arvore: assados na posicao de uma instancia representativa
                    R = {}
                    for nome, partes in D["prototipos"].items():
                        P = np.concatenate([m.P for _, m in partes]); N = np.concatenate([m.N for _, m in partes]); f = np.concatenate([np.full(len(m.P), FOLHA(mt)) for mt, m in partes]); T = []; o = 0
                        for _, m in partes: T.append(m.T+o); o += len(m.P)
                        T = np.concatenate(T); i = max((q for q in D["instancias"] if q[0] == nome), key=lambda q: q[1][1], default=(nome, (0, 60, 0), 1.0)); ob = malha_amostra(nome, P*i[2]+np.array(i[1]), N, T, f); E = assa_vertices(ob); bpy.data.objects.remove(ob); R[nome] = alisa(E, P, N, T, 1)
                    np.savez(f"{BK}/{modo}_I.npz", **R); print(f"{modo}:{a} {n}am {time.time()-t:.1f}s", flush=True); continue
                np.save(f"{BK}/{modo}_{a}.npy", r.astype(np.float32)); q = r[..., :3].reshape(-1, 3); print(f"{modo}:{a} {n}am {time.time()-t:.1f}s media={q.mean():.3f} p99={np.percentile(q, 99):.2f} max={q.max():.1f}", flush=True)
