"""Comprime texturas (KTX2/ETC1S), ceus e lightmaps (KTX2 HDR 6x6). uso: comprime.py tex|ceu|lm [filtro]"""
import json, os, subprocess, sys, tempfile
os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
AQ = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(AQ, "..", "web"); PUB = os.path.join(W, "public"); BU = os.path.join(AQ, "..", "ferramentas", "bin", "basisu"); TMP = os.path.join(AQ, "saida", "tmp"); os.makedirs(TMP, exist_ok=True); [os.makedirs(os.path.join(PUB, d), exist_ok=True) for d in ("tex", "lm", "dados")]
FALHAS = []
def bu(ent, sai, *op):
    r = subprocess.run([BU, "-ktx2", "-file", ent, "-output_file", sai, *op], capture_output=True, text=True)
    if r.returncode or not os.path.exists(sai): print("ERRO", ent, r.stdout[-600:], r.stderr[-300:]); FALHAS.append(sai); return 0
    return os.path.getsize(sai)
def tex(filtro=""):
    C = json.load(open(f"{W}/bruto/cena.json"))["materiais"]; J = {}
    for k, m in C.items():
        if k.startswith("ph:"):
            gr = any(x in k for x in ("chair", "pachira", "anthurium", "calathea", "fern", "coffee")); 
            for t, src in m.get("src", {}).items(): J["ph_"+k.split(":")[2]+{"d": "_d", "n": "_n", "arm": "_a"}[t]] = (f"{AQ}/acervo/{src}", (1024 if t == "d" else 512) if gr else (512 if t == "d" else 256), t)
        else:
            if "tex" in m: J[m["tex"]] = (f"{AQ}/saida/tex/{m['tex']}.png", 2048, "d")
            if "nor" in m: J[m["nor"]] = (f"{AQ}/saida/tex/{m['nor']}.png", 1024, "n")
    def faz(it):
        n, (src, L, t) = it; a = cv2.imread(src, -1)
        if a is None: print("sem", src); return 0
        if a.dtype == np.uint16: a = (a/257).astype(np.uint8)
        if max(a.shape[:2]) > L: a = cv2.resize(a, (L, L), interpolation=cv2.INTER_AREA)
        if a.ndim == 3 and a.shape[2] == 4 and t != "d": a = a[..., :3]
        f = f"{TMP}/{n}.png"; cv2.imwrite(f, a); op = ["-mipmap", "-comp_level", "2"]+(["-q", "215"] if t == "d" else ["-q", "235", "-linear"]+(["-normal_map"] if t == "n" else [])); s = bu(f, f"{PUB}/tex/{n}.ktx2", *op); os.remove(f); return s
    mt = lambda f: os.path.getmtime(f) if os.path.exists(f) else 0; J = {k: v for k, v in J.items() if filtro in k and mt(f"{PUB}/tex/{k}.ktx2") < mt(v[0])}
    with ThreadPoolExecutor(2) as ex: s = list(ex.map(faz, J.items()))
    d = f"{PUB}/tex"; print(len(s), "texturas novas; total", len(os.listdir(d)), f"{sum(os.path.getsize(f'{d}/{f}') for f in os.listdir(d))/1e6:.1f} MB")
def exr(f, a):
    """EXR minimo: RGB half, sem compressao (o OpenCV desta instalacao nao grava EXR)."""
    import struct
    h, w = a.shape[:2]; at = lambda n, t, d: n.encode()+b"\0"+t.encode()+b"\0"+struct.pack("<i", len(d))+d
    ch = b"".join(c+b"\0"+struct.pack("<iB3xii", 1, 0, 1, 1) for c in (b"B", b"G", b"R"))+b"\0"; bx = struct.pack("<4i", 0, 0, w-1, h-1)
    H = struct.pack("<ii", 20000630, 2)+at("channels", "chlist", ch)+at("compression", "compression", b"\0")+at("dataWindow", "box2i", bx)+at("displayWindow", "box2i", bx)+at("lineOrder", "lineOrder", b"\0")+at("pixelAspectRatio", "float", struct.pack("<f", 1))+at("screenWindowCenter", "v2f", struct.pack("<2f", 0, 0))+at("screenWindowWidth", "float", struct.pack("<f", 1))+b"\0"
    d = np.transpose(a[..., 2::-1].astype("<f2"), (0, 2, 1)); lin = w*6; o = len(H)+8*h
    with open(f, "wb") as g:
        g.write(H); g.write(np.arange(h, dtype="<u8").__mul__(lin+8).__add__(o).astype("<u8").tobytes())
        for y in range(h): g.write(struct.pack("<ii", y, lin)); g.write(d[y].tobytes())
def hdr(a, sai, lam="2000", mip=False):
    f = f"{TMP}/{os.path.basename(sai)}.exr"; exr(f, a); s = bu(f, sai, "-hdr_6x6i", "-lambda", lam, *(["-mipmap"] if mip else [])); os.remove(f); return s
def ceu():
    """Metade superior dos HDRIs (4k), calibrada com o mesmo fator usado no bake."""
    sys.path.insert(0, AQ); import cena_blender as CB
    for md, c in CB.CEU.items():
        a = cv2.imread(f"{AQ}/acervo/hdri/{c['hdr']}.hdr", -1)[..., 2::-1].astype(np.float32); b = a; b = cv2.resize(b, (512, 256), interpolation=cv2.INTER_AREA); L = b @ np.array([.2126, .7152, .0722], np.float32)
        b = b*np.minimum(1, c["teto"]/np.maximum(L, 1e-6))[..., None]; w = np.cos(np.linspace(-np.pi/2, np.pi/2, 256))[:, None, None]; k = c["media"]/((b[:128]*w[:128]).sum((0, 1))/(w[:128].sum()*512)).mean()
        a = np.clip(a[:1024]*k, 0, 40); s1 = hdr(a, f"{PUB}/lm/ceu_{md}.ktx2", "1500"); s2 = hdr(cv2.resize(a, (2048, 512), interpolation=cv2.INTER_AREA), f"{PUB}/lm/ceu_{md}_m.ktx2", "1500"); print(md, s1/1e6, s2/1e6)
def lm(filtro=""):
    """lightmaps limpos (limpa.py) -> KTX2 HDR 6x6 em 2048 e 1024 (_m, celulares)"""
    L = [f"{m}_{a}" for m in ("dia", "tarde", "art") for a in ("A0", "A1", "A2", "A3", "A4") if filtro in f"{m}_{a}"]; tem = lambda n: os.path.exists(f"{AQ}/saida/bake/limpo/{n}.npy")
    def faz(n):
        a = np.load(f"{AQ}/saida/bake/limpo/{n}.npy").astype(np.float32) if tem(n) else np.zeros((12, 12, 3), np.float32)      # atlas que este projeto nao usa (apartamento nao tem terreno): o site le os cinco
        if not tem(n): return n, hdr(a, f"{PUB}/lm/{n}.ktx2", LAMBDA)/1e6, hdr(a, f"{PUB}/lm/{n}_m.ktx2", LAMBDA)/1e6
        s1 = hdr(a, f"{PUB}/lm/{n}.ktx2", LAMBDA); s2 = hdr(cv2.resize(a, (1024, 1024), interpolation=cv2.INTER_AREA), f"{PUB}/lm/{n}_m.ktx2", LAMBDA); return n, s1/1e6, s2/1e6
    with ThreadPoolExecutor(2) as ex:
        for r in ex.map(faz, L): print("%s %.2f %.2f MB" % r, flush=True)
LAMBDA = "700"
if __name__ == "__main__":
    f = sys.argv[2] if len(sys.argv) > 2 else ""
    if sys.argv[1] == "tex": tex(f)
    if sys.argv[1] == "ceu": ceu()
    if sys.argv[1] == "lm": lm(f)
    if FALHAS: sys.exit(f"{len(FALHAS)} arquivo(s) nao comprimido(s): {FALHAS[:3]}")
