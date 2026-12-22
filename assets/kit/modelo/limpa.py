"""Remove o ruido dos lightmaps assados (OpenImageDenoise, via compositor do Blender) e preenche as bordas das ilhas.
uso: limpa.py [modo_atlas ...]   ex.: limpa.py dia_A0 art_A1   (sem argumentos: todos)   saida: saida/bake/limpo/*.npy (float16 RGB)"""
import os, sys, time
import bpy, cv2, numpy as np
AQ = os.path.dirname(os.path.abspath(__file__)); BK = os.path.join(AQ, "saida", "bake"); SAI = os.path.join(BK, "limpo"); os.makedirs(SAI, exist_ok=True)

def preenche(a, m):
    """push-pull: estende a luz das ilhas para os vazios, sem criar bordas escuras."""
    pir = [(a*m[..., None], m.astype(np.float32))]
    while pir[-1][0].shape[0] > 4:
        c, w = pir[-1]; h = c.shape[0]//2; pir.append((c.reshape(h, 2, h, 2, 3).sum((1, 3)), w.reshape(h, 2, h, 2).sum((1, 3)))); c2, w2 = pir[-1]; k = np.minimum(w2, 1)/np.maximum(w2, 1e-9); pir[-1] = (c2*k[..., None], w2*k)
    c, w = pir[-1]; x = c/np.maximum(w, 1e-9)[..., None]
    for c, w in pir[-2::-1]:
        x = cv2.resize(x, (c.shape[1], c.shape[0]), interpolation=cv2.INTER_LINEAR); x = c+x*(1-np.minimum(w, 1))[..., None]
    return x

MASC = {}
def mascara(at):
    """texels validos: cobertos pela malha e nao enterrados dentro de paredes/moveis (pretos nas tres luzes), que deixariam filetes escuros nos encontros."""
    if at not in MASC:
        s = 0; m = None
        for md in ("dia", "tarde", "art"):
            a = np.load(f"{BK}/{md}_{at}.npy", mmap_mode="r"); m = np.asarray(a[..., 3]) > .5; l = np.asarray(a[..., :3]).mean(-1); s = s+np.minimum(l/max(float(l[m].mean()), 1e-9), 20)
        s = s.astype(np.float32); w = m.astype(np.float32); med = lambda k: cv2.blur(s*w, (k, k))/np.maximum(cv2.blur(w, (k, k)), 1e-6); morto = m & (med(3) < .03*med(61)); g = cv2.dilate(morto.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        v = m & ~(g & (cv2.blur(morto.astype(np.float32), (3, 3)) > .2)); print(at, f"cobertos {m.mean():.3f} enterrados {(m & ~v).mean():.3f}"); MASC.clear(); MASC[at] = v
    return MASC[at]

def graos(x, e, m, r=np.random.default_rng(1)):
    """repete nos vazios o mesmo grao das ilhas vizinhas: sem isso o OIDN confunde o ruido de ilhas estreitas com textura e o preserva"""
    T = len(m); _, lab = cv2.distanceTransformWithLabels((~m).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); yy, xx = np.nonzero(m); ny = np.zeros(lab.max()+1, np.int32); nx = ny.copy(); ny[lab[m]] = yy; nx[lab[m]] = xx
    S = cv2.GaussianBlur(x, (0, 0), 4); R = np.clip(e/np.maximum(S, 1e-9), 0, 6); hy, hx = np.nonzero(~m); cy, cx = ny[lab[hy, hx]], nx[lab[hy, hx]]; f = np.zeros(len(hy), bool); out = np.ones((len(hy), 3), np.float32)
    for k in (14, 14, 8, 8, 4, 0):
        jy = np.clip(cy+r.integers(-k, k+1, len(cy)), 0, T-1); jx = np.clip(cx+r.integers(-k, k+1, len(cx)), 0, T-1); q = m[jy, jx] & ~f; out[q] = R[jy[q], jx[q]]; f |= q
    y = x.copy(); y[hy, hx] = x[hy, hx]*out; return y

def prepara(L):
    sc = bpy.context.scene; sc.render.resolution_x = sc.render.resolution_y = L; sc.render.resolution_percentage = 100
    t = bpy.data.node_groups.new("limpa", "CompositorNodeTree"); sc.compositing_node_group = t; t.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    im = t.nodes.new("CompositorNodeImage"); dn = t.nodes.new("CompositorNodeDenoise"); out = t.nodes.new("NodeGroupOutput"); vw = t.nodes.new("CompositorNodeViewer")
    for s in dn.inputs:
        if s.name == "HDR": s.default_value = True
        if s.name == "Prefilter":
            try: s.default_value = "None"
            except Exception: pass
        if s.name == "Quality":
            try: s.default_value = "High"
            except Exception: pass
    t.links.new(im.outputs[0], dn.inputs["Image"]); t.links.new(dn.outputs[0], out.inputs[0]); t.links.new(dn.outputs[0], vw.inputs[0]); sc.render.use_compositing = True
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; sc.render.engine = "BLENDER_WORKBENCH"; sc.render.use_sequencer = False
    f = sc.render.image_settings; f.file_format = "OPEN_EXR"; f.color_mode = "RGB"; f.color_depth = "32"; sc.view_settings.view_transform = "Raw"
    return im

def main(L):
    no = None
    for n in L:
        t0 = time.time(); a = np.load(f"{BK}/{n}.npy"); m = mascara(n.split("_")[1]); e = np.nan_to_num(a[..., :3], posinf=0, neginf=0); T = e.shape[0]
        lum = e @ np.array([.2126, .7152, .0722], np.float32)
        # fagulhas: limita cada texel a um multiplo da mediana local
        q = cv2.medianBlur(lum.astype(np.float32), 5); lim = np.maximum(q*6, np.percentile(lum[m], 30)); k = np.where(m & (lum > lim) & (q > 0), lim/np.maximum(lum, 1e-9), 1); e = e*k[..., None]
        esc = 1/max(float(np.mean(lum[m])), 1e-6); x = graos(preenche(e, m), e, m)*esc
        if no is None: no = prepara(T)
        im = bpy.data.images.new("ent", T, T, float_buffer=True, is_data=True); im.pixels.foreach_set(np.concatenate([x, np.ones((T, T, 1), np.float32)], -1).astype(np.float32).ravel()); im.update(); im.pack(); no.image = im
        sc = bpy.context.scene; sc.render.filepath = f"{SAI}/tmp_{n}.exr"; bpy.ops.render.render(write_still=True); v = bpy.data.images.load(sc.render.filepath); v.colorspace_settings.name = "Non-Color"; w = np.empty(len(v.pixels), np.float32); v.pixels.foreach_get(w); d = w.reshape(v.size[1], v.size[0], v.channels)[..., :3]; bpy.data.images.remove(v); os.remove(sc.render.filepath)
        assert d.shape[0] == T, d.shape
        d = np.maximum(d, 0)/esc; r = preenche(d, m); bpy.data.images.remove(im); np.save(f"{SAI}/{n}.npy", r.astype(np.float16)); print(f"{n} {time.time()-t0:.1f}s media {lum[m].mean():.4f} -> {(r[m] @ np.array([.2126, .7152, .0722])).mean():.4f}", flush=True)
if __name__ == "__main__":
    main([a for a in sys.argv[1:]] or [f"{m}_{a}" for a in ("A0", "A1", "A2", "A3", "A4") for m in ("dia", "tarde", "art") if os.path.exists(f"{BK}/{m}_{a}.npy")])
