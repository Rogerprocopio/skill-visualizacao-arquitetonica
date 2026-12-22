"""O que cada ponto da imagem mostra, calculado por raios a partir da camera de uma vista: material, profundidade e contornos da arquitetura.
Usado por confere.py (a IA mudou o projeto?), refina.py (que cor tem cada material na imagem?) e pedidos.py (o que aparece na foto?)."""
import json, math, os, pickle, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # traz mathutils
from mathutils import Vector
from mathutils.bvhtree import BVHTree
AQ = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(AQ); PROJ = os.environ.get("CASA_PROJETO", os.path.join(RAIZ, "projeto")); RIA = os.path.join(RAIZ, "render-ia")
PASSA = {"vidro", "vidro_box", "vidro_borda", "voal"}
vistas = lambda: json.load(open(os.path.join(PROJ, "vistas.json"), encoding="utf-8"))["vistas"]

def eixos(v, W, H):
    """camera -> (origem, direcoes HxWx3); fov horizontal"""
    o, a = np.array(v["pos"], float), np.array(v["alvo"], float); f = a-o; f /= np.linalg.norm(f); d = np.cross(f, [0, 0, 1]); d /= np.linalg.norm(d); c = np.cross(d, f); t = math.tan(math.radians(v.get("fov", 70))/2)
    x = ((np.arange(W)+.5)/W*2-1)*t; y = (1-(np.arange(H)+.5)/H*2)*t*H/W; D = f+x[None, :, None]*d+y[:, None, None]*c; return o, D/np.linalg.norm(D, axis=-1, keepdims=True), (f, d, c, t)
def projeta(v, p, asp=1.5):
    """ponto 3D -> (x, y, distancia) com x, y em 0..1 na imagem; None atras da camera"""
    o, _, (f, d, c, t) = eixos(v, 2, 2); q = np.array(p, float)-o; z = q @ f
    return None if z < .05 else (float((q @ d)/z/t/2+.5), float(.5-(q @ c)/z/t*asp/2), float(np.linalg.norm(q)))

class Malha:
    def __init__(s, malhas):
        P, T, M, b = [], [], [], 0; s.mats = sorted({m["mat"] for m in malhas}); ix = {k: i for i, k in enumerate(s.mats)}; s.tipo = {m["mat"]: m["tipo"] for m in malhas}
        for m in malhas:
            if m["tipo"] in "XGI" or m["mat"] in PASSA: continue
            P.append(m["P"]); T.append(np.asarray(m["T"])+b); M.append(np.full(len(m["T"]), ix[m["mat"]])); b += len(m["P"])
        s.M = np.concatenate(M); s.b = BVHTree.FromPolygons(np.concatenate(P).tolist(), np.concatenate(T).tolist(), all_triangles=True)
    def ve(s, v, W, H):
        """(indice do material ou -1, distancia, normal) em cada ponto"""
        o, D, _ = eixos(v, W, H); I = np.full((H, W), -1, np.int32); Z = np.full((H, W), 1e3, np.float32); N = np.zeros((H, W, 3), np.float32); o_ = Vector(o); rc = s.b.ray_cast; M = s.M
        for j in range(H):
            for i, d in enumerate(D[j].tolist()):
                loc, n, f, z = rc(o_, d)
                if f is not None: I[j, i] = M[f]; Z[j, i] = z; N[j, i] = n
        return I, Z, N

def completa(): return Malha(pickle.load(open(os.path.join(AQ, "saida", "cena.pkl"), "rb"))["malhas"])
def arquitetura():
    """so o que vem do projeto: paredes, lajes, telhado, esquadrias, escadas, guarda-corpos"""
    os.environ.setdefault("ATLAS", "1024"); import contextlib, io, construir, externos, arquitetura as A
    from geo import Cena
    with contextlib.redirect_stdout(io.StringIO()): C = Cena(); A.tudo(C); M = construir.finaliza(C)
    return Malha(M)
def contornos(I, Z, N):
    """arestas visiveis: salto de profundidade ou quina"""
    e = np.zeros(I.shape, bool)
    for ax in (0, 1):
        a = [slice(None)]*2; b = [slice(None)]*2; a[ax] = slice(1, None); b[ax] = slice(None, -1); a, b = tuple(a), tuple(b)
        q = (np.abs(Z[a]-Z[b]) > .05+.04*np.minimum(Z[a], Z[b])) | ((N[a]*N[b]).sum(-1) < .85) & (np.minimum(Z[a], Z[b]) < 500); e[a] |= q
    return e
