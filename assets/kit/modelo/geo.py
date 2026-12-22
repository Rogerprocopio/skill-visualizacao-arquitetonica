"""Nucleo geometrico: solidos por faixas de altura, regioes planas com lightmap, malhas livres e empacotamento de atlas."""
import math
from collections import defaultdict

import numpy as np
import shapely
from shapely.geometry import Polygon, MultiPolygon, box, LineString
from shapely.ops import unary_union

EPS = 1e-4


def rect(r):
    return box(r[0], r[1], r[2], r[3])


def polys(g):
    """Itera pelos poligonos validos de uma geometria."""
    if g.is_empty:
        return []
    if not g.is_valid:
        g = shapely.make_valid(g)
    if isinstance(g, Polygon):
        return [g] if g.area > 1e-5 else []
    return [p for p in getattr(g, "geoms", []) if isinstance(p, Polygon) and p.area > 1e-5]


def snap(g):
    return shapely.set_precision(g, 1e-4)


def triangula(poly):
    poly = shapely.set_precision(poly, 1e-4)
    geoms = []
    for p in polys(poly):
        p = shapely.simplify(p, 2e-5)
        try:
            geoms += list(shapely.constrained_delaunay_triangles(p).geoms)
        except shapely.errors.GEOSException:      # polígono degenerado: abre/fecha 0,2 mm e tenta de novo
            for q in polys(p.buffer(-2e-4, join_style=2).buffer(2e-4, join_style=2)):
                geoms += list(shapely.constrained_delaunay_triangles(q).geoms)
    out = []
    for t in geoms:
        c = np.array(t.exterior.coords)[:3]
        if (c[1, 0] - c[0, 0]) * (c[2, 1] - c[0, 1]) - (c[2, 0] - c[0, 0]) * (c[1, 1] - c[0, 1]) < 0:
            c = c[::-1]
        out.append(c)
    return np.array(out).reshape(-1, 3, 2) if out else np.zeros((0, 3, 2))


# =============================================================================== solidos
class Solido:
    """Uniao booleana de prismas verticais; devolve apenas as faces realmente visiveis."""

    def __init__(self):
        self.pos, self.neg = [], []

    def add(self, poly, z0, z1):
        self.pos.append((poly if hasattr(poly, "area") else rect(poly), round(z0, 4), round(z1, 4)))

    def sub(self, poly, z0, z1):
        self.neg.append((poly if hasattr(poly, "area") else rect(poly), round(z0, 4), round(z1, 4)))

    def faces(self):
        zs = sorted({z for _, a, b in self.pos + self.neg for z in (a, b)})
        bands = []
        for a, b in zip(zs[:-1], zs[1:]):
            m = (a + b) / 2
            u = unary_union([p for p, z0, z1 in self.pos if z0 < m < z1] or [Polygon()])
            n = [p for p, z0, z1 in self.neg if z0 < m < z1]
            if n:
                u = u.difference(unary_union(n))
            bands.append((a, b, snap(u)))
        vert = defaultdict(list); tortos = []
        for a, b, u in bands:
            for p in polys(u):
                p = shapely.geometry.polygon.orient(p, 1)
                for ring in [p.exterior, *p.interiors]:
                    c = list(ring.coords)
                    for (x0, y0), (x1, y1) in zip(c[:-1], c[1:]):
                        L = math.hypot(x1 - x0, y1 - y0)
                        if L < EPS:
                            continue
                        nx, ny = (y1 - y0) / L, (x0 - x1) / L        # normal = direita do percurso anti-horario
                        if abs(nx) < .002: nx, ny = 0.0, math.copysign(1.0, ny)
                        elif abs(ny) < .002: nx, ny = math.copysign(1.0, nx), 0.0
                        d = nx * x0 + ny * y0
                        if nx and ny:       # inclinada: aproveita um plano ja visto (o arredondamento dos vertices muda o angulo de leve)
                            q = next((t for t in tortos if abs(t[0] - nx) + abs(t[1] - ny) < .012 and abs(t[0] * x0 + t[1] * y0 - t[2]) < .003 and abs(t[0] * x1 + t[1] * y1 - t[2]) < .003), None)
                            if q is None:
                                q = (nx, ny, d); tortos.append(q)
                            nx, ny, d = q
                        else:
                            d = round(d, 3)
                        s0, s1 = -ny * x0 + nx * y0, -ny * x1 + nx * y1
                        vert[(nx, ny, d)].append(box(min(s0, s1), a, max(s0, s1), b))
        V = [(k, snap(unary_union(v))) for k, v in vert.items()]
        H = defaultdict(list)
        E = Polygon()
        for i in range(len(bands) + 1):
            lo = bands[i - 1][2] if i > 0 else E
            hi = bands[i][2] if i < len(bands) else E
            z = zs[i]
            top, bot = lo.difference(hi), hi.difference(lo)
            for p in polys(top):
                H[(z, 1)].append(p)
            for p in polys(bot):
                H[(z, -1)].append(p)
        return V, [(k, unary_union(v)) for k, v in H.items()]


# =============================================================================== malhas livres (iluminacao por vertice)
class Malha:
    __slots__ = ("P", "N", "UV", "T")

    def __init__(self, P, N, UV, T):
        self.P = np.asarray(P, np.float64).reshape(-1, 3)
        self.N = np.asarray(N, np.float64).reshape(-1, 3)
        self.UV = np.asarray(UV, np.float64).reshape(-1, 2)
        self.T = np.asarray(T, np.int64).reshape(-1, 3)

    def copia(self):
        return Malha(self.P.copy(), self.N.copy(), self.UV.copy(), self.T.copy())

    def mover(self, x=0, y=0, z=0):
        self.P = self.P + np.array([x, y, z])
        return self

    def escala(self, sx, sy=None, sz=None):
        s = np.array([sx, sx if sy is None else sy, sx if sz is None else sz], float)
        self.P = self.P * s
        n = self.N / s
        self.N = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        if np.prod(s) < 0:
            self.T = self.T[:, ::-1]
        return self

    def rot(self, ang, eixo="z"):
        c, s = math.cos(ang), math.sin(ang)
        R = {"z": [[c, -s, 0], [s, c, 0], [0, 0, 1]], "x": [[1, 0, 0], [0, c, -s], [0, s, c]],
             "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]]}[eixo]
        R = np.array(R)
        self.P = self.P @ R.T
        self.N = self.N @ R.T
        return self

    def graus(self, g, eixo="z"):
        return self.rot(math.radians(g), eixo)

    def uvesc(self, su, sv=None):
        self.UV = self.UV * np.array([su, su if sv is None else sv])
        return self

    def uvgira(self):
        self.UV = self.UV[:, ::-1].copy()
        return self


def junta(ms):
    ms = [m for m in ms if m is not None and len(m.P)]
    off, T = 0, []
    for m in ms:
        T.append(m.T + off)
        off += len(m.P)
    return Malha(np.concatenate([m.P for m in ms]), np.concatenate([m.N for m in ms]),
                 np.concatenate([m.UV for m in ms]), np.concatenate(T))


def _comps(e, n):
    """rotulo do componente conexo de cada no (arestas e, n nos)"""
    l = np.arange(n)
    while True:
        a = l.copy(); mn = np.minimum(l[e[:, 0]], l[e[:, 1]])
        for q in (e[:, 0], e[:, 1], l[e[:, 0]], l[e[:, 1]]): np.minimum.at(a, q, mn)
        while True:
            b = a[a]
            if (b == a).all(): break
            a = b
        if (a == l).all(): return np.unique(a, return_inverse=True)[1].ravel()
        l = a


def orienta(m):
    """Deixa faces e normais para fora, pois o navegador descarta o verso: 1) alinha faces vizinhas entre si; 2) escolhe o lado de cada peca
    (fechada: pelo volume; aberta: pela normal de origem); 3) corrige as normais que ficaram contra as faces."""
    P, N, T = m.P, m.N, m.T.copy()
    if not len(T): return m
    inv = np.unique(np.round(P*2e4).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); W = inv[T]; F = len(T); e = np.concatenate([W[:, [0, 1]], W[:, [1, 2]], W[:, [2, 0]]]); M = inv.max()+1
    c = _comps(e, M)[W[:, 0]]; k = c.max()+1; bom = (W[:, 0] != W[:, 1]) & (W[:, 1] != W[:, 2]) & (W[:, 0] != W[:, 2]); b3 = np.tile(bom, 3); face = np.tile(np.arange(F), 3)
    ed = np.sort(e, 1); ch = ed[:, 0].astype(np.int64)*M+ed[:, 1]; _, ie, ct = np.unique(ch[b3], return_inverse=True, return_counts=True); ie = ie.ravel(); cnt = np.zeros(3*F, int); cnt[b3] = ct[ie]
    borda = (cnt == 1).reshape(3, -1).any(0)
    par = np.where(cnt == 2)[0]; par = par[np.argsort(ch[par], kind="stable")].reshape(-1, 2)   # arestas com exatamente duas faces
    contra = e[par[:, 0], 0] == e[par[:, 1], 0]; fa, fb = face[par[:, 0]], face[par[:, 1]]; ruins = np.zeros(k, bool); ruins[c[fa[contra]]] = True; vira = np.zeros(F, bool)
    if ruins.any():
        q = ruins[c[fa]]; viz = {}
        for a, b, x in zip(fa[q].tolist(), fb[q].tolist(), contra[q].tolist()): viz.setdefault(a, []).append((b, x)); viz.setdefault(b, []).append((a, x))
        visto = {}
        for f0 in viz:
            if f0 in visto: continue
            visto[f0] = False; pilha = [f0]
            while pilha:
                f = pilha.pop(); s0 = visto[f]
                for g_, x in viz[f]:
                    if g_ not in visto: visto[g_] = s0 ^ x; pilha.append(g_)
        fs = np.fromiter(visto.keys(), int); vira[fs] = np.fromiter(visto.values(), bool)
        # ilhas ligadas por arestas proprias (uma peca soldada pode ter varias): cada uma escolhe o seu lado
        c = _comps(np.stack([fa, fb], 1), F); k = c.max()+1
    T[vira] = T[vira][:, ::-1]; g = np.cross(P[T[:, 1]]-P[T[:, 0]], P[T[:, 2]]-P[T[:, 0]]); nt = np.bincount(c, minlength=k); c0 = np.stack([np.bincount(c, P[T[:, 0], i], k)/np.maximum(nt, 1) for i in range(3)], 1)
    vol = np.bincount(c, ((P[T[:, 0]]-c0[c])*g).sum(1), k); fech = np.bincount(c, borda, k) <= nt*.02; con = np.bincount(c, (N[T].sum(1)*g).sum(1), k)
    v = np.where(fech, vol < 0, con < 0)[c]; T[v] = T[v][:, ::-1]; g[v] = -g[v]
    G = np.zeros_like(P)
    for i in range(3): np.add.at(G, T[:, i], g)
    N = np.where((N*G).sum(1, keepdims=True) < 0, -N, N); return Malha(P, N, m.UV, T)


def grade_idx(nu, nv, flip=False):
    i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing="ij")
    a = (i * nv + j).ravel()
    b, c, d = a + nv, a + nv + 1, a + 1
    T = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    return T[:, ::-1] if flip else T


def suaviza(m, tol=1e-4):
    """Recalcula normais suaves unindo vertices coincidentes."""
    k = np.round(m.P / tol).astype(np.int64)
    _, inv = np.unique(k, axis=0, return_inverse=True)
    inv = inv.ravel()
    a, b, c = m.P[m.T[:, 0]], m.P[m.T[:, 1]], m.P[m.T[:, 2]]
    fn = np.cross(b - a, c - a)
    acc = np.zeros((inv.max() + 1, 3))
    for q in range(3):
        np.add.at(acc, inv[m.T[:, q]], fn)
    n = acc[inv]
    m.N = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    return m


def _eixo(L, r, seg, sub):
    """Coordenadas ao longo de uma aresta: cantos arredondados + miolo subdividido."""
    h = L / 2 - r
    t = [math.tan(math.pi / 4 * k / seg) * r for k in range(1, seg + 1)] if r > 0 else []
    n = max(1, int(math.ceil(2 * h / sub))) if h > 1e-6 else 1
    mid = list(np.linspace(-h, h, n + 1)) if h > 1e-6 else [0.0]
    return np.array([-h - a for a in reversed(t)] + mid + [h + a for a in t])


def caixa(w, d, h, r=0.0, seg=2, sub=0.3, puff=(0, 0, 0), sem=""):
    """Caixa arredondada centrada em x/y e apoiada em z=0. puff = abaulamento por eixo. sem = faces omitidas (ex.: 'b' base)."""
    r = min(r, w / 2 - 1e-4, d / 2 - 1e-4, h / 2 - 1e-4) if r > 0 else 0
    ax = [_eixo(L, r, seg, sub) for L in (w, d, h)]
    H = np.array([w / 2, d / 2, h / 2])
    out = []
    for axis, sgn, cod in ((0, 1, "r"), (0, -1, "l"), (1, 1, "f"), (1, -1, "t"), (2, 1, "c"), (2, -1, "b")):
        if cod in sem:
            continue
        ua, va = [(1, 2), (2, 0), (0, 1)][axis]
        U, V = np.meshgrid(ax[ua], ax[va], indexing="ij")
        q = np.zeros(U.shape + (3,))
        q[..., ua], q[..., va], q[..., axis] = U, V, sgn * H[axis]
        inner = H - r
        cl = np.clip(q, -inner, inner)
        dv = q - cl
        if r > 0:
            ln = np.linalg.norm(dv, axis=-1, keepdims=True)
            n = dv / np.maximum(ln, 1e-9)
            p = cl + n * r
        else:
            n = np.zeros_like(q)
            n[..., axis] = sgn
            p = q
        uv = np.stack([U, V], -1)
        out.append(Malha(p.reshape(-1, 3), n.reshape(-1, 3), uv.reshape(-1, 2), grade_idx(len(ax[ua]), len(ax[va]), sgn < 0)))
    m = junta(out)
    if any(puff):
        f = np.ones(len(m.P))
        rel = m.P / H
        dp = np.zeros_like(m.P)
        for k in range(3):
            o = [j for j in range(3) if j != k]
            w_ = (1 - np.clip(np.abs(rel[:, o[0]]), 0, 1) ** 2.2) * (1 - np.clip(np.abs(rel[:, o[1]]), 0, 1) ** 2.2)
            dp[:, k] = np.sign(rel[:, k]) * puff[k] * w_ * np.abs(rel[:, k])
        m.P = m.P + dp * f[:, None]
        suaviza(m)
    m.P[:, 2] += h / 2
    return m


def cx(x0, y0, z0, x1, y1, z1, r=0.0, seg=2, sub=0.3, puff=(0, 0, 0), sem=""):
    """Caixa por limites absolutos."""
    return caixa(x1 - x0, y1 - y0, z1 - z0, r, seg, sub, puff, sem).mover((x0 + x1) / 2, (y0 + y1) / 2, z0)


def torno(perfil, n=24, suave=True, uv=(1, 1)):
    """Solido de revolucao em torno de z. perfil = [(raio, z), ...] de baixo para cima."""
    pf = np.array(perfil, float)
    if not suave:
        pf = np.repeat(pf, 2, axis=0)[1:-1]
    a = np.linspace(0, 2 * math.pi, n + 1)
    R, A = np.meshgrid(pf[:, 0], a, indexing="ij")
    Z = np.repeat(pf[:, 1:2], n + 1, 1)
    P = np.stack([R * np.cos(A), R * np.sin(A), Z], -1)
    d = np.gradient(pf, axis=0) if suave else np.repeat(np.diff(np.array(perfil, float), axis=0), 2, axis=0)
    nr, nz = d[:, 1], -d[:, 0]
    ln = np.maximum(np.hypot(nr, nz), 1e-9)
    nr, nz = nr / ln, nz / ln
    N = np.stack([nr[:, None] * np.cos(A), nr[:, None] * np.sin(A), np.repeat(nz[:, None], n + 1, 1)], -1)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pf, axis=0).T))])
    rm = max(pf[:, 0].max(), 1e-3)
    UV = np.stack([A * rm * uv[0], np.repeat(s[:, None], n + 1, 1) * uv[1]], -1)
    return Malha(P.reshape(-1, 3), N.reshape(-1, 3), UV.reshape(-1, 2), grade_idx(len(pf), n + 1, True))


def cilindro(r, h, n=20, tampa=True, sub=0.4, r2=None):
    r2 = r if r2 is None else r2
    k = max(1, int(math.ceil(h / sub)))
    z = np.linspace(0, h, k + 1)
    lado = torno([(r + (r2 - r) * t / h, t) for t in z], n)
    ms = [lado]
    if tampa:
        ms += [disco(r2, n).mover(0, 0, h), disco(r, n).graus(180, "x")]
    return junta(ms)


def disco(r, n=20, r0=0.0):
    a = np.linspace(0, 2 * math.pi, n + 1)[:-1]
    if r0 > 0:
        P = np.concatenate([np.stack([r0 * np.cos(a), r0 * np.sin(a), 0 * a], 1), np.stack([r * np.cos(a), r * np.sin(a), 0 * a], 1)])
        i = np.arange(n)
        j = (i + 1) % n
        T = np.concatenate([np.stack([i, i + n, j + n], 1), np.stack([i, j + n, j], 1)])
    else:
        P = np.concatenate([[[0, 0, 0]], np.stack([r * np.cos(a), r * np.sin(a), 0 * a], 1)])
        i = np.arange(n)
        T = np.stack([0 * i, 1 + i, 1 + (i + 1) % n], 1)
    return Malha(P, np.tile([0, 0, 1.0], (len(P), 1)), P[:, :2], T)


def tubo(pts, r, n=10, tampa=True, fechado=False):
    """Tubo ao longo de uma polilinha."""
    pts = np.array(pts, float)
    if fechado:
        pts = np.concatenate([pts, pts[:1]])
    t = np.gradient(pts, axis=0)
    if fechado:
        t[0] = t[-1] = (pts[1] - pts[0]) + (pts[-1] - pts[-2])
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    up = np.array([0, 0, 1.0]) if abs(t[0][2]) < 0.9 else np.array([1.0, 0, 0])
    a = np.linspace(0, 2 * math.pi, n + 1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    P, N, UV = [], [], []
    e1 = np.cross(up, t[0])
    e1 /= np.linalg.norm(e1)
    rr = np.broadcast_to(np.asarray(r, float), (len(pts),))
    for i in range(len(pts)):
        e1 = e1 - t[i] * np.dot(e1, t[i])
        e1 /= max(np.linalg.norm(e1), 1e-9)
        e2 = np.cross(t[i], e1)
        # compensa o estreitamento nas quinas
        k = 1.0
        if 0 < i < len(pts) - 1:
            d1 = pts[i] - pts[i - 1]
            d1 /= max(np.linalg.norm(d1), 1e-9)
            k = 1 / max(np.dot(d1, t[i]), 0.5)
        nn = np.outer(np.cos(a), e1) + np.outer(np.sin(a), e2)
        P.append(pts[i] + nn * rr[i] * k)
        N.append(nn)
        UV.append(np.stack([a * rr[i], np.full(n + 1, s[i])], 1))
    m = Malha(np.concatenate(P), np.concatenate(N), np.concatenate(UV), grade_idx(len(pts), n + 1, False))
    ms = [m]
    if tampa and not fechado:
        for i, sg in ((0, -1), (len(pts) - 1, 1)):
            ring = P[i][:-1]
            c = pts[i]
            q = np.concatenate([[c], ring])
            j = np.arange(n)
            T = np.stack([0 * j, 1 + j, 1 + (j + 1) % n], 1)
            ms.append(Malha(q, np.tile(t[i] * sg, (n + 1, 1)), q[:, :2], T if sg > 0 else T[:, ::-1]))
    return junta(ms)


def reta(a, b, r, n=10, sub=0.5):
    a, b = np.array(a, float), np.array(b, float)
    k = max(1, int(np.ceil(np.linalg.norm(b - a) / sub)))
    return tubo([a + (b - a) * i / k for i in range(k + 1)], r, n)


def esfera(r, nu=20, nv=12, sz=1.0):
    pf = [(max(1e-4, r * math.sin(math.pi * i / nv)), -r * sz * math.cos(math.pi * i / nv)) for i in range(nv + 1)]
    return torno(pf, nu)


def campo(x0, y0, x1, y1, f, passo=0.05, dupla=False):
    """Superficie z=f(X,Y) amostrada em grade."""
    nx, ny = max(2, int(math.ceil((x1 - x0) / passo)) + 1), max(2, int(math.ceil((y1 - y0) / passo)) + 1)
    X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny), indexing="ij")
    Z = f(X, Y)
    P = np.stack([X, Y, Z], -1).reshape(-1, 3)
    m = Malha(P, np.zeros_like(P), P[:, :2].copy(), grade_idx(nx, ny))
    return suaviza(m)


def quadri(a, b, c, d, sub=None):
    """Quadrilatero a-b-c-d (anti-horario visto de frente), opcionalmente subdividido."""
    a, b, c, d = [np.array(p, float) for p in (a, b, c, d)]
    lu, lv = max(np.linalg.norm(b - a), np.linalg.norm(c - d)), max(np.linalg.norm(d - a), np.linalg.norm(c - b))
    nu = 1 if not sub else max(1, int(math.ceil(lu / sub)))
    nv = 1 if not sub else max(1, int(math.ceil(lv / sub)))
    S, T = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing="ij")
    S, T = S[..., None], T[..., None]
    P = (a * (1 - S) + b * S) * (1 - T) + (d * (1 - S) + c * S) * T
    n = np.cross(b - a, d - a)
    n = n / np.linalg.norm(n)
    UV = np.concatenate([S * lu, T * lv], -1)
    return Malha(P.reshape(-1, 3), np.tile(n, (P.shape[0] * P.shape[1], 1)), UV.reshape(-1, 2), grade_idx(nu + 1, nv + 1))


# =============================================================================== cena
class Reg:
    """Regiao plana iluminada por lightmap."""
    __slots__ = ("poly", "o", "U", "V", "N", "mat", "zona", "camada", "dens", "rot", "zf", "passo", "atlas", "uvlocal")

    def __init__(s, poly, o, U, V, N, mat, zona, camada, dens=1.0, rot=False, zf=None, passo=0.5, atlas=None, uvlocal=False):
        s.poly, s.o, s.U, s.V, s.N = poly, np.array(o, float), np.array(U, float), np.array(V, float), np.array(N, float)
        s.mat, s.zona, s.camada, s.dens, s.rot, s.zf, s.passo, s.atlas, s.uvlocal = mat, zona, camada, dens, rot, zf, passo, atlas, uvlocal


class Cena:
    def __init__(self):
        self.regs = []
        self.livres = []     # (Malha, mat, zona, camada, tipo)  tipo: V vertice, G vidro, D dinamico, E emissivo
        self.luzes = []      # luzes para o bake noturno
        self.colisores = []  # caixas x0,y0,z0,x1,y1,z1
        self.pontos = {}
        self.portais = []    # aberturas por onde o ceu ilumina os interiores: (centro, normal para dentro, largura, altura)
        self.instancias, self.prototipos = [], {}

    # ---- regioes
    def plano(self, n, d, poly, mat, zona, camada, **k):
        """Regiao vertical no plano n.p = d, com poly em (s, z) e s = t.p, t = (-ny, nx)."""
        nx, ny = float(n[0]), float(n[1])
        for p in polys(poly):
            self.regs.append(Reg(p, (nx * d, ny * d, 0), (-ny, nx, 0), (0, 0, 1), (nx, ny, 0), mat, zona, camada, **k))

    def insere(self, L, x, y, z, rot, zona=None, camada=None, dens=1.0):
        """Traz para ca tudo o que foi montado na cena local L (moveis, esquadrias), girado de 'rot' graus em torno de z e movido."""
        a = math.radians(rot); c, s = math.cos(a), math.sin(a); c, s = (round(c), round(s)) if abs(round(rot / 90) * 90 - rot) < 1e-6 else (c, s)
        R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]); T = np.array([x, y, z], float); g = lambda v: tuple(R @ np.array(v, float)); zn, cm = lambda q: zona or q, lambda q: camada or q
        for r in L.regs:
            zf = r.zf and (lambda X, Y, f=r.zf: f(*(R.T[:2, :2] @ np.array([X - x, Y - y]))) + z)
            self.regs.append(Reg(r.poly, R @ r.o + T, g(r.U), g(r.V), g(r.N), r.mat, zn(r.zona), cm(r.camada), dens=r.dens * dens, rot=r.rot, zf=zf, passo=r.passo, atlas=r.atlas, uvlocal=r.uvlocal or bool(rot)))
        for m, mt, zo, ca, tp in L.livres:
            q = m.copia(); q.P = q.P @ R.T + T; q.N = q.N @ R.T; self.livres.append((q, mt, zn(zo), cm(ca), tp))
        for l in L.luzes:
            l = dict(l); l["pos"] = g(l["pos"] ) ; l["pos"] = tuple(np.array(l["pos"]) + T); l["dire"] = g(l.get("dire", (0, 0, -1))); l["giro"] = l.get("giro", 0) + rot; self.luzes.append(l)
        for x0, y0, z0, x1, y1, z1 in L.colisores:
            # caixa girada: cobre com caixas pequenas alinhadas aos eixos quando o angulo nao e reto
            reto = abs(c * s) < 1e-6; w, h = x1 - x0, y1 - y0; k = .22; nx, ny = (1, 1) if reto else (max(1, int(math.ceil(w / k))), max(1, int(math.ceil(h / k))))
            for i in range(nx):
                for j in range(ny):
                    if not reto and 0 < i < nx - 1 and 0 < j < ny - 1: continue
                    q = np.array([(x0 + w * (i + a_) / nx, y0 + h * (j + b_) / ny) for a_ in (0, 1) for b_ in (0, 1)]) @ R[:2, :2].T + T[:2]
                    self.colisores.append((*q.min(0), z0 + z, *q.max(0), z1 + z))

    def ficha(self):
        return len(self.regs), len(self.livres), len(self.luzes)

    def hor(self, poly, z, cima, mat, zona, camada, **k):
        for p in polys(poly):
            if cima:
                self.regs.append(Reg(p, (0, 0, z), (1, 0, 0), (0, 1, 0), (0, 0, 1), mat, zona, camada, **k))
            else:   # espelha u para manter orientacao anti-horaria
                q = shapely.affinity.scale(p, -1, 1, origin=(0, 0))
                self.regs.append(Reg(q, (0, 0, z), (-1, 0, 0), (0, 1, 0), (0, 0, -1), mat, zona, camada, **k))

    def ver(self, eixo, c, sinal, poly, mat, zona, camada, **k):
        """Regiao vertical; poly em (s,z), s = coordenada ao longo da parede."""
        for p in polys(poly):
            if eixo == "x":
                U, N = (0, sinal, 0), (sinal, 0, 0)
                o = (c, 0, 0)
            else:
                U, N = (-sinal, 0, 0), (0, sinal, 0)
                o = (0, c, 0)
            su = sinal if eixo == "x" else -sinal
            q = p if su > 0 else shapely.affinity.scale(p, -1, 1, origin=(0, 0))
            self.regs.append(Reg(q, o, U, (0, 0, 1), N, mat, zona, camada, **k))

    def relevo(self, poly, zf, mat, zona, camada, passo=0.5, **k):
        for p in polys(poly):
            self.regs.append(Reg(p, (0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), mat, zona, camada, zf=zf, passo=passo, **k))

    def quad(self, a, b, c, d, mat, zona, camada, **k):
        """Quadrilatero plano arbitrario com lightmap."""
        a, b, c, d = [np.array(p, float) for p in (a, b, c, d)]
        U = (b - a) / np.linalg.norm(b - a)
        N = np.cross(b - a, d - a)
        N /= np.linalg.norm(N)
        V = np.cross(N, U)
        pts = [((p - a) @ U, (p - a) @ V) for p in (a, b, c, d)]
        k.setdefault("uvlocal", True)
        self.regs.append(Reg(Polygon(pts), a, U, V, N, mat, zona, camada, **k))

    def cubo(self, x0, y0, z0, x1, y1, z1, mat, zona, camada, sem="", rot=False, dens=1.0, atlas="A4", mats=None, col=False):
        """Caixa de faces planas com lightmap (moveis retos). sem: faces omitidas entre l r t(frente -y) f(fundo +y) b c."""
        m = lambda c: (mats or {}).get(c, mat)
        k = dict(rot=rot, dens=dens, atlas=atlas)
        if "l" not in sem: self.ver("x", x0, -1, box(y0, z0, y1, z1), m("l"), zona, camada, **k)
        if "r" not in sem: self.ver("x", x1, 1, box(y0, z0, y1, z1), m("r"), zona, camada, **k)
        if "t" not in sem: self.ver("y", y0, -1, box(x0, z0, x1, z1), m("t"), zona, camada, **k)
        if "f" not in sem: self.ver("y", y1, 1, box(x0, z0, x1, z1), m("f"), zona, camada, **k)
        if "c" not in sem: self.hor(box(x0, y0, x1, y1), z1, True, m("c"), zona, camada, **k)
        if "b" not in sem: self.hor(box(x0, y0, x1, y1), z0, False, m("b"), zona, camada, **k)
        if col:
            self.colisores.append((x0, y0, z0, x1, y1, z1))

    # ---- malhas livres
    def add(self, malha, mat, zona, camada, tipo="V"):
        if malha is not None and len(malha.T):
            self.livres.append((malha, mat, zona, camada, tipo))

    def colide(self, x0, y0, z0, x1, y1, z1):
        self.colisores.append((min(x0, x1), min(y0, y1), z0, max(x0, x1), max(y0, y1), z1))

    def luz(self, **k):
        self.luzes.append(k)


# =============================================================================== triangulacao + atlas
def malha_reg(r):
    """Triangula a regiao. Devolve P, N, UV(textura, em metros), LM(coordenadas planas u,v) e T."""
    if r.zf is None:
        tri = triangula(r.poly)
    else:
        x0, y0, x1, y1 = r.poly.bounds
        s = r.passo
        cs = []
        gx = np.arange(math.floor(x0 / s), math.ceil(x1 / s)) * s
        gy = np.arange(math.floor(y0 / s), math.ceil(y1 / s)) * s
        shapely.prepare(r.poly)
        for a in gx:
            for b in gy:
                c = box(a, b, a + s, b + s)
                if r.poly.contains(c):
                    cs.append(np.array([[(a, b), (a + s, b), (a + s, b + s)], [(a, b), (a + s, b + s), (a, b + s)]]))
                elif r.poly.intersects(c):
                    for q in polys(r.poly.intersection(c)):
                        cs.append(triangula(q))
        tri = np.concatenate(cs)
    uv = tri.reshape(-1, 2)
    if len(uv) == 0:
        return None
    k, idx, inv = np.unique(np.round(uv * 1e5).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    uv = uv[idx]
    T = inv.reshape(-1, 3)
    P = r.o + uv[:, :1] * r.U + uv[:, 1:] * r.V
    N = np.tile(r.N, (len(P), 1))
    if r.zf is not None:
        P[:, 2] = [r.zf(x, y) for x, y in P[:, :2]]
        e = 0.02
        dzx = np.array([(r.zf(x + e, y) - r.zf(x - e, y)) / (2 * e) for x, y in P[:, :2]])
        dzy = np.array([(r.zf(x, y + e) - r.zf(x, y - e)) / (2 * e) for x, y in P[:, :2]])
        N = np.stack([-dzx, -dzy, np.ones(len(P))], 1)
        N /= np.linalg.norm(N, axis=1, keepdims=True)
    if r.uvlocal:
        tx = uv.copy()
    else:
        a = np.abs(r.N)
        if a[2] < .5 and min(a[0], a[1]) > .01:
            tx = np.stack([uv[:, 0], P[:, 2]], 1)
        elif a[2] > 0.5:
            tx = P[:, :2].copy()
        elif a[0] > 0.5:
            tx = P[:, [1, 2]].copy()
        else:
            tx = P[:, [0, 2]].copy()
    if r.rot:
        tx = tx[:, ::-1].copy()
    return P, N, tx, uv, T


def empacota(tams, lado, pad=3):
    """Empacotamento em prateleiras com preenchimento (skyline simples). tams: lista (w,h) em texels. None se nao couber."""
    ordem = sorted(range(len(tams)), key=lambda i: (-tams[i][1], -tams[i][0]))
    sky = [(0, 0, lado)]  # x, y, largura
    pos = [None] * len(tams)
    for i in ordem:
        w, h = tams[i][0] + pad * 2, tams[i][1] + pad * 2
        if w > lado or h > lado:
            return None
        best = None
        for s in range(len(sky)):
            x, y = sky[s][0], 0
            if x + w > lado:
                break
            rest, t = w, s
            while rest > 0:
                y = max(y, sky[t][1])
                rest -= sky[t][2]
                t += 1
            if y + h > lado:
                continue
            if best is None or y + h < best[0] or (y + h == best[0] and sky[s][2] < best[3]):
                best = (y + h, x, y, sky[s][2])
        if best is None:
            return None
        _, x, y, _ = best
        pos[i] = (x + pad, y + pad)
        novo, x1 = [], x + w
        for sx, sy, sw in sky:
            if sx + sw <= x or sx >= x1:
                novo.append((sx, sy, sw))
            else:
                if sx < x:
                    novo.append((sx, sy, x - sx))
                if sx + sw > x1:
                    novo.append((x1, sy, sx + sw - x1))
        novo.append((x, y + h, w))
        novo.sort()
        sky = []
        for s in novo:
            if sky and sky[-1][1] == s[1] and sky[-1][0] + sky[-1][2] == s[0]:
                sky[-1] = (sky[-1][0], s[1], sky[-1][2] + s[2])
            else:
                sky.append(s)
    return pos


def monta_atlas(regs, lado=2048, dmax=120.0, pad=3):
    """Escolhe a maior densidade que cabe no atlas e devolve malhas com UV de lightmap em 0..1."""
    ms = []
    for r in regs:
        m = malha_reg(r)
        if m is None:
            continue
        lm = m[3]
        lo, hi = lm.min(0), lm.max(0)
        ms.append((r, m, lo, hi - lo))
    lo_d, hi_d, res = 4.0, dmax, None

    def tenta(d):
        t = [(max(2, int(math.ceil(e[3][0] * d * e[0].dens))), max(2, int(math.ceil(e[3][1] * d * e[0].dens)))) for e in ms]
        return t, empacota(t, lado, pad)

    t, p = tenta(dmax)
    if p:
        res = (dmax, t, p)
    else:
        for _ in range(9):
            d = (lo_d + hi_d) / 2
            t, p = tenta(d)
            if p:
                res, lo_d = (d, t, p), d
            else:
                hi_d = d
    d, tams, pos = res
    out = []
    for (r, m, lo, ext), (w, h), (x, y) in zip(ms, tams, pos):
        P, N, tx, lm, T = m
        q = (lm - lo) / np.maximum(ext, 1e-6)
        uv1 = (np.array([x, y]) + q * np.array([w, h])) / lado
        out.append((r, P, N, tx, uv1, T))
    return d, out
