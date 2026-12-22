"""Biblioteca de pecas: moveis, loucas, metais, luminarias, tecidos e objetos (geometria pura; quem posiciona e moveis.py)."""
import math
import numpy as np
from shapely.geometry import box, Polygon
import acervo
from geo import (Malha, caixa, cilindro, cx, disco, esfera, grade_idx, junta, quadri, reta, suaviza, torno, tubo, campo)

rng = np.random.default_rng(7)

def spot_quadrado(C, x, y, z, zona, camada, pot=14, ang=95, mist=.7):
    """Luminaria quadrada de embutir: aro escuro, interior em cobre."""
    a = .052; ms = [cx(x-a, y-a, z-.004, x+a, y-a+.012, z, sem="c"), cx(x-a, y+a-.012, z-.004, x+a, y+a, z, sem="c"), cx(x-a, y-a, z-.004, x-a+.012, y+a, z, sem="c"), cx(x+a-.012, y-a, z-.004, x+a, y+a, z, sem="c")]
    C.add(junta(ms), "bronze", zona, camada); C.add(disco(.058, 4).rot(math.pi/4).graus(180, "x").mover(x, y, z-.001), "cobre", zona, camada); C.add(disco(.030, 16).graus(180, "x").mover(x, y, z-.002), "led_quente", zona, camada, "E")
    C.luz(tipo="spot", pos=(x, y, z-.015), ang=ang, pot=pot, cor="quente", raio=.03, mist=mist)

# =============================================================================== utilitarios
def poe(C, nome, x, y, z, rot, zona, camada, esc=1.0, col=True, troca=None):
    ps = acervo.pega(nome)
    lo, hi = np.full(3, 9e9), np.full(3, -9e9)
    for mt, m in ps:
        m.escala(esc).graus(rot).mover(x, y, z)
        lo, hi = np.minimum(lo, m.P.min(0)), np.maximum(hi, m.P.max(0))
        C.add(m, (troca or {}).get(mt.split(":")[-1], mt), zona, camada)
    if col: C.colide(*lo, *hi)

def almofada(w, d, h, n=12):
    """Almofada solta: contorno levemente concavo e centro cheio."""
    ms = []
    for s in (1, -1):
        U, V = np.meshgrid(np.linspace(-1, 1, n + 1), np.linspace(-1, 1, n + 1), indexing="ij")
        k = .06
        X = U * w / 2 * (1 - k * (1 - V**2) * np.abs(U)**3); Y = V * d / 2 * (1 - k * (1 - U**2) * np.abs(V)**3)
        Z = s * h / 2 * ((1 - np.abs(U)**3.0) * (1 - np.abs(V)**3.0))**.55
        P = np.stack([X, Y, Z], -1).reshape(-1, 3)
        ms.append(Malha(P, np.zeros_like(P), np.stack([X, Y], -1).reshape(-1, 2), grade_idx(n + 1, n + 1, s < 0)))
    return suaviza(junta(ms))

def pano(w, d, cair, h_ruga=.006, passo=.06, r=.03, seed=0, lados=(1, 1, 1, 1)):
    """Tecido apoiado sobre um retangulo w x d, caindo 'cair' nas bordas (lados: x-,x+,y-,y+)."""
    cxm, cxp, cym, cyp = [cair * l for l in lados]
    s = np.linspace(-w/2 - cxm, w/2 + cxp, int((w + cxm + cxp) / passo) + 1); t = np.linspace(-d/2 - cym, d/2 + cyp, int((d + cym + cyp) / passo) + 1)
    S, T = np.meshgrid(s, t, indexing="ij")
    def dobra(q, L):
        e = np.maximum(np.abs(q) - L/2, 0); a = np.minimum(e / r, math.pi/2)
        fora = np.where(e < r*math.pi/2, r*np.sin(a), r); baixo = np.where(e < r*math.pi/2, r*(1-np.cos(a)), r + e - r*math.pi/2)
        return np.sign(q) * (np.minimum(np.abs(q), L/2) + fora), baixo
    X, zx = dobra(S, w); Y, zy = dobra(T, d); Z = -np.maximum(zx, zy)
    f = np.random.default_rng(seed).uniform(0, 6.28, 8)
    rg = (np.sin(S*7.3+T*3.1+f[0]) + .7*np.sin(S*-4.7+T*8.9+f[1]) + .5*np.sin(S*15+T*11+f[2]) + .4*np.sin(S*23-T*17+f[3]))
    q = np.clip(np.maximum(zx, zy)*6, 0, 1)
    Z = Z + rg*h_ruga*(1-q*.6); X = X + np.sign(S)*(zx > r)*(.012*np.sin(T*18+f[4]) + .008*np.sin(T*31+f[5])); Y = Y + np.sign(T)*(zy > r)*(.012*np.sin(S*18+f[6]) + .008*np.sin(S*33+f[7]))
    P = np.stack([X, Y, Z], -1).reshape(-1, 3)
    return suaviza(Malha(P, np.zeros_like(P), np.stack([S, T], -1).reshape(-1, 2), grade_idx(len(s), len(t))))

def cortina(C, eixo, s0, s1, c, z0, z1, zona, camada, seed=0, mat="cortina", onda=.11, amp=.032):
    n = max(8, int((s1 - s0) / onda * 8)); s = np.linspace(s0, s1, n + 1); v = np.linspace(0, 1, 9)
    S, V = np.meshgrid(s, v, indexing="ij"); f = np.random.default_rng(seed).uniform(0, 6.28, 4)
    A = amp * (1 - .35*V) * (np.sin(S / onda * 2*math.pi + .5*np.sin(S*3+f[0])) + .18*np.sin(S*9+f[1]+V*1.5)); Z = z0 + (z1 - z0) * V
    P = np.stack([S, c + A, Z], -1) if eixo == "y" else np.stack([c + A, S, Z], -1)
    m = suaviza(Malha(P.reshape(-1, 3), np.zeros((P.size//3, 3)), np.stack([S*1.6, Z], -1).reshape(-1, 2), grade_idx(n + 1, 9)))
    C.add(m, mat, zona, camada, "V")
    a, b = ((s0, c - .02, z1), (s1, c + .02, z1 + .02)) if eixo == "y" else ((c - .02, s0, z1), (c + .02, s1, z1 + .02))
    C.add(cx(*a, *b), "aluminio", zona, camada)

def fita(C, x0, y0, z0, x1, y1, z1, pos, tam, pot, zona, camada, dire=(0, 0, -1), cor="quente", mat="led_quente"):
    C.add(cx(x0, y0, z0, x1, y1, z1), mat, zona, camada, "E"); C.luz(tipo="area", pos=pos, tam=tam, pot=pot, cor=cor, dire=dire)

def tv(C, eixo, c, s, sinal, z, larg, zona, camada, vao=.03):
    h = larg * .5625; d = .035
    a0, a1 = c + sinal*vao, c + sinal*(vao + d)
    if eixo == "x":
        C.add(cx(min(a0, a1), s-larg/2, z-h/2, max(a0, a1), s+larg/2, z+h/2, .006, 2, .3), "plastico_preto", zona, camada)
        q = a1 + sinal*.0015; p = [(q, s-sinal*(-larg/2+.008), z-h/2+.012), (q, s+sinal*(-larg/2+.008), z-h/2+.012)]
        p = [(q, s-sinal*(larg/2-.008), z-h/2+.012), (q, s+sinal*(larg/2-.008), z-h/2+.012), (q, s+sinal*(larg/2-.008), z+h/2-.008), (q, s-sinal*(larg/2-.008), z+h/2-.008)]
    else:
        C.add(cx(s-larg/2, min(a0, a1), z-h/2, s+larg/2, max(a0, a1), z+h/2, .006, 2, .3), "plastico_preto", zona, camada)
        q = a1 + sinal*.0015; p = [(s+sinal*(larg/2-.008), q, z-h/2+.012), (s-sinal*(larg/2-.008), q, z-h/2+.012), (s-sinal*(larg/2-.008), q, z+h/2-.008), (s+sinal*(larg/2-.008), q, z+h/2-.008)]
    C.add(quadri(*p, sub=.4), "tela_preta", zona, camada)

def armario(C, x0, y0, z0, x1, y1, z1, frente, n, mat, zona, camada, puxador="cava", rodape=.08, sem="b", dens=1.0, atlas="A4", tampo=None, col=True, zdiv=None, corpo=None):
    """Corpo de armario com portas (folga de 3 mm). frente: x+ x- y+ y-"""
    e, g = .019, .0025
    ax, sg = frente[0], 1 if frente[1] == "+" else -1
    if ax == "y":
        yb0, yb1 = (y0, y1 - e) if sg > 0 else (y0 + e, y1)
        C.cubo(x0, yb0, z0 + rodape, x1, yb1, z1, corpo or mat, zona, camada, sem=sem, dens=dens, atlas=atlas, rot=False)
        if rodape: C.ver("y", (y1 - .06) if sg > 0 else (y0 + .06), sg, box(x0, z0, x1, z0 + rodape), "laca_grafite", zona, camada, atlas=atlas, dens=dens*.6)
    else:
        xb0, xb1 = (x0, x1 - e) if sg > 0 else (x0 + e, x1)
        C.cubo(xb0, y0, z0 + rodape, xb1, y1, z1, corpo or mat, zona, camada, sem=sem, dens=dens, atlas=atlas, rot=False)
        if rodape: C.ver("x", (x1 - .06) if sg > 0 else (x0 + .06), sg, box(y0, z0, y1, z0 + rodape), "laca_grafite", zona, camada, atlas=atlas, dens=dens*.6)
    a, b = (x0, x1) if ax == "x" and False else ((x0, x1) if ax == "y" else (y0, y1))
    L = (b - a) / n; zs = [z0 + rodape] + (zdiv or []) + [z1]
    for i in range(n):
        for k in range(len(zs) - 1):
            s0, s1, w0, w1 = a + i*L + g, a + (i+1)*L - g, zs[k] + g, zs[k+1] - g - (.025 if puxador == "cava" and k == len(zs)-2 and not tampo is None else 0)
            if ax == "y": r = (s0, y1 - e, w0, s1, y1, w1) if sg > 0 else (s0, y0, w0, s1, y0 + e, w1)
            else: r = (x1 - e, s0, w0, x1, s1, w1) if sg > 0 else (x0, s0, w0, x0 + e, s1, w1)
            C.cubo(*r, mat, zona, camada, sem={"y+": "t", "y-": "f", "x+": "l", "x-": "r"}[frente], dens=dens, atlas=atlas)
            if puxador == "perfil":
                sp = s1 - .035 if i % 2 == 0 else s0 + .035; h0 = max(w0 + .1, min((w0+w1)/2 - .3, w1 - .7)); h1 = min(h0 + .6, w1 - .05)
                q = {"y+": (sp-.007, y1, h0, sp+.007, y1+.022, h1), "y-": (sp-.007, y0-.022, h0, sp+.007, y0, h1), "x+": (x1, sp-.007, h0, x1+.022, sp+.007, h1), "x-": (x0-.022, sp-.007, h0, x0, sp+.007, h1)}[frente]
                C.add(cx(*q), "metal_preto", zona, camada)
    if col: C.colide(x0, y0, z0, x1, y1, z1)

def roupas(C, eixo, s0, s1, c, z, zona, camada, seed=0, comp=(.75, 1.05)):
    """Cabideiro com roupas."""
    r = np.random.default_rng(seed)
    a, b = ((s0, c, z), (s1, c, z)) if eixo == "x" else ((c, s0, z), (c, s1, z))
    C.add(reta(a, b, .013, 10, .4), "cromado", zona, camada)
    s = s0 + .06
    while s < s1 - .05:
        L, w, e = r.uniform(*comp), r.uniform(.40, .46), r.uniform(.018, .035); mt = ["roupa_a", "roupa_b", "roupa_c", "roupa_d", "roupa_c", "roupa_a"][r.integers(6)]
        P = []
        for zz, k, ee in ((-.09, .16, .010), (-.12, .85, .016), (-.2, 1.0, .02), (-L*.6, .93, e), (-L, 1.0, e*1.1)):
            P.append((zz, w*k/2, ee))
        ms = []
        zs = np.array([p[0] for p in P]); ww = np.array([p[1] for p in P]); ee = np.array([p[2] for p in P])/2
        t = np.linspace(-1, 1, 7)
        for sg in (1, -1):
            U, K = np.meshgrid(t, np.arange(len(P)), indexing="ij")
            Yy = U*ww[K]; Xx = sg*ee[K]*np.sqrt(np.maximum(0, 1-(U*.97)**2)) + .006*np.sin(U*7+K+s*40)
            q = np.stack([Xx, Yy, zs[K]], -1).reshape(-1, 3)
            ms.append(Malha(q, np.zeros_like(q), q[:, 1:], grade_idx(7, len(P), sg < 0)))
        m = suaviza(junta(ms)).graus(r.uniform(-7, 7))
        if eixo == "x": m.mover(s, c, z)
        else: m.graus(90).mover(c, s, z)
        C.add(m, mt, zona, camada); s += e + r.uniform(.012, .045)

def cama(C, x, y, w, l, rot, zona, camada, z, manta="tecido_terra", seed=0, cab=True, cab_mat="carvalho"):
    """Cama com a cabeceira em -x local (origem no centro do lado da cabeceira)."""
    ps = []
    ps.append((caixa(l - .06, w - .04, .26, .02, 2, .3).mover(l/2, 0, .06), "tecido_cinza"))
    ps.append((caixa(l - .04, w - .02, .26, .06, 3, .25).mover(l/2, 0, .32), "lencol"))
    ed = pano(l - .52, w + .0, .30, .0045, .055, .05, seed, (0, 1, 1, 1)); ed.mover(.52 + (l - .52)/2 - .02, 0, .60); ps.append((ed, "lencol"))
    dob = caixa(.30, w + .10, .045, .02, 2, .12, (0, 0, .008)).mover(.62, 0, .592); ps.append((dob, "tecido_claro"))
    mt = pano(.62, w + .05, .34, .004, .05, .05, seed + 3, (0, 0, 1, 1)); mt.mover(l - .50, 0, .640); ps.append((mt, manta))
    n = 2 if w > 1.2 else 1
    for i in range(n):
        yy = (i - (n-1)/2) * (w/2)
        ps.append((almofada(.46, .66 if n == 2 else .62, .17).graus(-58, "y").mover(.17, yy, .74), "lencol"))
        ps.append((almofada(.44, .62 if n == 2 else .58, .16).graus(-50, "y").mover(.31, yy + .01, .72), "tecido_claro"))
    ps.append((almofada(.30, .50, .13).graus(-52, "y").mover(.43, 0, .70), manta))
    for m, mt_ in ps: C.add(m.graus(rot).mover(x, y, z), mt_, zona, camada)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    q = [(x + a*c - b*s, y + a*s + b*c) for a in (0, l) for b in (-w/2, w/2)]
    C.colide(min(p[0] for p in q), min(p[1] for p in q), z, max(p[0] for p in q), max(p[1] for p in q), z + .6)

def vaso(C, x, y, z, r, h, planta, zona, camada, esc=1.0, rot=0, mat="vaso_cimento", col=True):
    C.add(torno([(.0001, 0), (r*.78, 0), (r*.80, .01), (r, h), (r*.93, h), (r*.90, h-.04), (.0001, h-.045)], 28).mover(x, y, z), mat, zona, camada)
    ps = acervo.pega(planta)
    for mt, m in ps: C.add(m.escala(esc).graus(rot).mover(x, y, z + h - .05), mt, zona, camada)
    if col: C.colide(x-r, y-r, z, x+r, y+r, z+h+.4)

def cadeira_jantar(C, x, y, z, rot, zona, camada):
    """Cadeira estofada de encosto curvo e pes de madeira. Frente em +y local."""
    n, k = 18, 9; t = np.linspace(-1.18, 1.18, n+1); v = np.linspace(0, 1, k+1); T, V = np.meshgrid(t, v, indexing="ij"); ms = []
    topo = .80-.13*np.abs(T/1.18)**2.6; R0 = .235+.035*V
    for s, d in ((1, .0), (-1, .042)):
        R = R0-d*np.sin(np.pi*np.clip(V*.9+.08, 0, 1))**.35*(1-.25*np.abs(T/1.18)**6); Z = .40+(topo-.40)*V; P = np.stack([R*np.sin(T)*1.02, -R*np.cos(T)+.01-.05*V, Z], -1).reshape(-1, 3)
        ms.append(Malha(P, np.zeros_like(P), np.stack([T*.25, Z], -1).reshape(-1, 2), grade_idx(n+1, k+1, s < 0)))
    enc = suaviza(junta(ms), 4e-3); ass = caixa(.47, .46, .085, .036, 3, .12, (0, 0, .014)).mover(0, .02, .395)
    C.add(junta([enc, ass]).graus(rot).mover(x, y, z), "tecido_cinza", zona, camada)
    pes = [reta((sx*.17, sy*.17, .40), (sx*.215, sy*.215, 0), .015, 10, .4) for sx in (-1, 1) for sy in (-1, 1)]; C.add(junta(pes+[caixa(.36, .36, .02).mover(0, .01, .385)]).graus(rot).mover(x, y, z), "nogueira", zona, camada)

def cadeira_esc(C, x, y, z, rot, zona, camada):
    ms = [caixa(.48, .47, .08, .035, 3, .12, (0, 0, .012)).mover(0, 0, .42), caixa(.44, .06, .52, .028, 3, .12, (0, .012, 0)).graus(-10, "x").mover(0, -.25, .56)]
    mm = [cilindro(.028, .30, 14).mover(0, 0, .12), cilindro(.05, .05, 16).mover(0, 0, .09)]
    for i in range(5):
        a = 2*math.pi*i/5; mm += [reta((0, 0, .10), (.29*math.cos(a), .29*math.sin(a), .065), .016, 8), esfera(.027, 10, 6).mover(.29*math.cos(a), .29*math.sin(a), .027)]
    for s in (-1, 1): mm += [tubo([(s*.24, -.12, .45), (s*.29, -.10, .50), (s*.29, -.08, .66)], .012, 8), caixa(.05, .24, .025, .01, 2).mover(s*.29, -.02, .66)]
    mm.append(reta((0, -.20, .44), (0, -.27, .62), .016, 8))
    for m, mt in ((junta(ms), "tecido_grafite"), (junta(mm), "plastico_preto")): C.add(m.graus(rot).mover(x, y, z), mt, zona, camada)

def quadro(C, eixo, c, s, sinal, z, w, h, mat, zona, camada, mold="metal_preto"):
    d = .028; a, b = sorted((c, c + sinal*d))
    if eixo == "x":
        C.add(cx(a, s-w/2, z-h/2, b, s+w/2, z+h/2, .003, 1), mold, zona, camada); q = c + sinal*(d+.0015); u = [(q, s-sinal*(w/2-.02), z-h/2+.02), (q, s+sinal*(w/2-.02), z-h/2+.02), (q, s+sinal*(w/2-.02), z+h/2-.02), (q, s-sinal*(w/2-.02), z+h/2-.02)]
    else:
        C.add(cx(s-w/2, a, z-h/2, s+w/2, b, z+h/2, .003, 1), mold, zona, camada); q = c + sinal*(d+.0015); u = [(s+sinal*(w/2-.02), q, z-h/2+.02), (s-sinal*(w/2-.02), q, z-h/2+.02), (s-sinal*(w/2-.02), q, z+h/2-.02), (s+sinal*(w/2-.02), q, z+h/2-.02)]
    m = quadri(*u); m.UV = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], float); C.add(m, mat, zona, camada)

def livros(C, x0, y, z, n, zona, camada, eixo="y", seed=0, prof=.17):
    r = np.random.default_rng(seed); s = x0
    for _ in range(n):
        e, h = r.uniform(.018, .042), r.uniform(.19, .27); mt = ["papel", "roupa_b", "tecido_terra", "tecido_verde", "laca_branca", "roupa_a", "laca_grafite"][r.integers(7)]
        C.add(cx(y - prof/2, s, z, y + prof/2, s + e, z + h, .002, 1) if eixo == "y" else cx(s, y - prof/2, z, s + e, y + prof/2, z + h, .002, 1), mt, zona, camada); s += e + .001
    return s

# =============================================================================== loucas e metais
def torneira(C, x, y, z, rot, zona, camada, h=.28, alc=.17, mat="metal_preto"):
    a = [(0, 0, 0), (0, 0, h*.7)] + [(alc/2*(1-math.cos(t)), 0, h*.7 + alc/2*math.sin(t)) for t in np.linspace(.3, math.pi, 9)] + [(alc, 0, h*.62)]
    m = junta([tubo(a, .011, 10), cilindro(.024, .02, 16), reta((0, .02, .06), (0, .06, .075), .007, 8)])
    C.add(m.graus(rot).mover(x, y, z), mat, zona, camada)

def bacia(C, x, y, z, rot, zona, camada):
    """Bacia com caixa acoplada; parede em -x local."""
    def sec(a, b, xc, zz, n=28):
        t = np.linspace(0, 2*math.pi, n+1); return np.stack([xc + a*np.cos(t)*(1 + .06*np.cos(t)), b*np.sin(t), np.full(n+1, zz)], 1)
    S = [sec(.17, .11, .33, 0), sec(.18, .12, .33, .02), sec(.18, .12, .33, .12), sec(.21, .155, .355, .26), sec(.245, .182, .39, .37), sec(.25, .186, .395, .395), sec(.245, .18, .395, .402)]
    P = np.array(S).reshape(-1, 3); corpo = suaviza(Malha(P, np.zeros_like(P), P[:, :2], grade_idx(len(S), 29, True)))
    T = [sec(.248, .188, .395, .404), sec(.252, .19, .395, .41), sec(.25, .188, .395, .428), sec(.22, .16, .395, .436), sec(.0001, .0001, .395, .438)]
    P = np.array(T).reshape(-1, 3); tampa = suaviza(Malha(P, np.zeros_like(P), P[:, :2], grade_idx(len(T), 29, True)))
    cx_ = caixa(.17, .37, .37, .03, 3, .15).mover(.10, 0, .40); base = caixa(.24, .24, .40, .04, 3, .15).mover(.13, 0, 0)
    C.add(junta([corpo, tampa, cx_, base]).graus(rot).mover(x, y, z), "ceramica", zona, camada)
    C.add(cilindro(.022, .006, 16).mover(.10, 0, .77).graus(rot).mover(x, y, z), "cromado", zona, camada)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot)); q = [(x+a*c-b*s, y+a*s+b*c) for a in (0, .64) for b in (-.19, .19)]
    C.colide(min(p[0] for p in q), min(p[1] for p in q), z, max(p[0] for p in q), max(p[1] for p in q), z+.45)

def cuba(C, x, y, z, w, d, zona, camada, redonda=False, mat="ceramica", h=.12):
    if redonda:
        r = w/2; C.add(torno([(r*.55, 0), (r*.8, .01), (r, h), (r*.965, h), (r*.76, .025), (.0001, .018)], 32).mover(x, y, z), mat, zona, camada)
    else:
        e = .012; ms = [cx(-w/2, -d/2, 0, w/2, d/2, .012), cx(-w/2, -d/2, 0, -w/2+e, d/2, h), cx(w/2-e, -d/2, 0, w/2, d/2, h), cx(-w/2, -d/2, 0, w/2, -d/2+e, h), cx(-w/2, d/2-e, 0, w/2, d/2, h)]
        C.add(junta(ms).mover(x, y, z), mat, zona, camada)
    C.add(cilindro(.02, .004, 14).mover(x, y, z+.018), "cromado", zona, camada)

def chuveiro_q(C, x, y, zp, dx, dy, zona, camada, h=2.05, mat="cromado"):
    """Ducha quadrada de parede com registro."""
    b = .30; q = lambda a, c, e0, e1, z0, z1: cx(min(x+dx*e0, x+dx*e1)-(a if dy else 0), min(y+dy*e0, y+dy*e1)-(a if dx else 0), z0, max(x+dx*e0, x+dx*e1)+(a if dy else 0), max(y+dy*e0, y+dy*e1)+(a if dx else 0), z1, .004, 1)
    ms = [q(.055, 0, 0, .012, zp+h-.02, zp+h+.09), q(.014, 0, .01, b, zp+h+.02, zp+h+.045), cx(x+dx*b-.12, y+dy*b-.12, zp+h-.006, x+dx*b+.12, y+dy*b+.12, zp+h+.012, .004, 1), cx(x+dx*b-.018, y+dy*b-.018, zp+h, x+dx*b+.018, y+dy*b+.018, zp+h+.03), q(.06, 0, 0, .012, zp+1.05, zp+1.17), q(.022, 0, .012, .05, zp+1.085, zp+1.13), q(.008, 0, .05, .075, zp+1.05, zp+1.13)]
    C.add(junta(ms), mat, zona, camada)

def chuveiro(C, x, y, zp, dx, dy, zona, camada, h=2.12):
    b = .38; ms = [reta((x, y, zp+h), (x+dx*b, y+dy*b, zp+h), .011, 10), cilindro(.12, .012, 28).mover(x+dx*b, y+dy*b, zp+h-.03), cilindro(.012, .03, 10).mover(x+dx*b, y+dy*b, zp+h-.025)]
    e = (.004, .10); q = cx(-.05, -.05, 0, .05, .05, .012, .003).graus(90, "x" if dy else "y")
    for hz in (1.05, 1.25): ms.append(q.copia().mover(x + dx*.004, y + dy*.004, zp + hz)); ms.append(reta((x, y, zp+hz), (x+dx*.05, y+dy*.05, zp+hz), .012, 10))
    C.add(junta(ms), "metal_preto", zona, camada)

def box_vidro(C, a, b, z, h, zona, camada, vao=None):
    a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b-a); u = (b-a)/L; f = (vao or L)/L; p = lambda t, k: tuple(a + (b-a)*t) + (z+k,)
    C.add(quadri(p(0, .01), p(f, .01), p(f, h), p(0, h)), "vidro_box", zona, camada, "G")
    C.add(junta([reta(p(0, h), p(1, h), .012, 8), reta(p(0, .01), p(f, .01), .008, 6)]), "metal_preto", zona, camada)
    q = a + (b-a)*f; C.colide(min(a[0], q[0])-.02, min(a[1], q[1])-.02, z, max(a[0], q[0])+.02, max(a[1], q[1])+.02, z+h)

def espelho(C, eixo, c, s, sinal, z, w, h, zona, camada, led=14):
    q = c + sinal*.03
    p = [(q, s-sinal*w/2, z-h/2), (q, s+sinal*w/2, z-h/2), (q, s+sinal*w/2, z+h/2), (q, s-sinal*w/2, z+h/2)] if eixo == "x" else [(s+sinal*w/2, q, z-h/2), (s-sinal*w/2, q, z-h/2), (s-sinal*w/2, q, z+h/2), (s+sinal*w/2, q, z+h/2)]
    C.add(quadri(*p), "espelho", zona, camada, "R")
    a, b = sorted((c + sinal*.012, c + sinal*.028)); g = .012
    r = (a, s-w/2-g, z-h/2-g, b, s+w/2+g, z+h/2+g) if eixo == "x" else (s-w/2-g, a, z-h/2-g, s+w/2+g, b, z+h/2+g)
    C.add(cx(*r), "led_quente", zona, camada, "E")
    if led:
        pos = (c+sinal*.10, s, z) if eixo == "x" else (s, c+sinal*.10, z); C.luz(tipo="area", pos=pos, tam=(w, h) if eixo != "x" else (h, w), pot=led, cor="neutra", dire=(sinal, 0, 0) if eixo == "x" else (0, sinal, 0))

def bancada(C, x0, y0, x1, y1, z, frente, zona, camada, mat="granito", gab="carvalho", n=1, h=.36, esp=.04, alt=.86):
    """Bancada suspensa de banheiro."""
    C.cubo(x0, y0, z+alt-esp, x1, y1, z+alt, mat, zona, camada, dens=1.1)
    m = .02; r = {"x+": (x0, y0+m, x1-m, y1-m), "x-": (x0+m, y0+m, x1, y1-m), "y+": (x0+m, y0, x1-m, y1-m), "y-": (x0+m, y0+m, x1-m, y1)}[frente]
    armario(C, r[0], r[1], z+alt-esp-h, r[2], r[3], z+alt-esp-.004, frente, n, gab, zona, camada, rodape=0, sem="", puxador="none", col=False)
    C.colide(x0, y0, z, x1, y1, z+alt)


def monitor(C, x, y, z, rot, zn, cam):
    ms = [caixa(.02, .60, .35, .005, 1).mover(-.02, 0, .13), caixa(.16, .22, .008, .003, 1).mover(-.03, 0, 0), caixa(.02, .05, .16).mover(-.05, 0, 0)]; C.add(junta(ms).graus(rot).mover(x, y, z), "plastico_preto", zn, cam)
    q = quadri((-.0085, -.29, .14), (-.0085, .29, .14), (-.0085, .29, .47), (-.0085, -.29, .47)); C.add(q.graus(rot).mover(x, y, z), "tela_preta", zn, cam)
    C.add(junta([caixa(.13, .42, .012, .004, 1).mover(.20, 0, 0), caixa(.10, .06, .02, .009, 2).mover(.20, .30, 0)]).graus(rot).mover(x, y, z), "laca_branca", zn, cam)

def sapatos(C, a, b, c, z, zn, cam, seed):
    r = np.random.default_rng(seed); x = a + .10
    while x < b - .08:
        mt = ["couro", "plastico_preto", "laca_branca", "tecido_terra"][r.integers(4)]
        for d in (-.042, .042): C.add(junta([caixa(.075, .25, .05, .024, 2, .1).mover(x+d, c, z), caixa(.07, .12, .055, .025, 2, .1).mover(x+d, c-.06, z+.035)]), mt, zn, cam)
        x += .20

def toalha(C, eixo, c, s, sinal, z, zn, cam):
    a = c + sinal*.06; p, q = ((a, s-.28, z), (a, s+.28, z)) if eixo == "x" else ((s-.28, a, z), (s+.28, a, z)); C.add(junta([reta(p, q, .009, 8)] + [reta(t, ((c, t[1], t[2]) if eixo == "x" else (t[0], c, t[2])), .008, 8) for t in (p, q)]), "metal_preto", zn, cam)
    r = (a-.02, s-.22, z-.55, a+.02, s+.22, z+.015) if eixo == "x" else (s-.22, a-.02, z-.55, s+.22, a+.02, z+.015); C.add(cx(*r, .014, 2, .1), "lencol", zn, cam)

def abajur(C, x, y, z, zn, cam):
    C.add(torno([(.0001, 0), (.06, 0), (.075, .03), (.07, .13), (.02, .19), (.012, .24), (.0001, .24)], 24).mover(x, y, z), "vaso_cimento", zn, cam)
    C.add(junta([torno([(.13, .22), (.10, .40)], 28).mover(x, y, z)]), "cortina", zn, cam); C.add(esfera(.04, 12, 8).mover(x, y, z+.30), "led_quente", zn, cam, "E"); C.luz(tipo="ponto", pos=(x, y, z+.30), pot=5, cor="quente", raio=.05)

def balizador(C, eixo, c, s, sinal, z, zn, cam, pot=1.2, cor="quente"):
    a, b = sorted((c, c + sinal*.006)); r = (s-.045, a, z-.02, s+.045, b, z+.02) if eixo == "y" else (a, s-.045, z-.02, b, s+.045, z+.02)
    C.add(cx(*r), "led_quente", zn, cam, "E"); pos = (s, c+sinal*.03, z) if eixo == "y" else (c+sinal*.03, s, z); C.luz(tipo="spot", pos=pos, dire=(0, sinal, -.9) if eixo == "y" else (sinal, 0, -.9), ang=120, pot=pot, cor=cor, raio=.02)

def espreguicadeira(C, x, y, z, rot, enc=35, mat="deck_mov"):
    ms = [caixa(.045, 1.95, .06, .006, 1, .3).mover(s*.32, 0, .24) for s in (-1, 1)] + [caixa(.05, .05, .24, .004, 1).mover(s*.30, py, 0) for s in (-1, 1) for py in (-.85, .75)] + [caixa(.60, .07, .018, .003, 1, .3).mover(0, -.92+i*.09, .285) for i in range(14)]
    e = junta([caixa(.60, .07, .018, .003, 1, .3).mover(0, i*.09+.04, 0) for i in range(8)] + [caixa(.035, .72, .035, .004, 1, .3).mover(s*.27, .36, -.03) for s in (-1, 1)]).graus(enc, "x").mover(0, .28, .30)
    C.add(junta(ms+[e]).graus(rot).mover(x, y, z), "madeira_degrau", "ext", "ext")
    f = [caixa(.58, 1.22, .07, .03, 2, .15, (0, 0, .008)).mover(0, -.33, .30), caixa(.58, .74, .07, .03, 2, .15, (0, 0, .008)).mover(0, .37, 0).graus(enc, "x").mover(0, .28, .325), almofada(.42, .24, .10).graus(enc, "x").mover(0, .28+.60*math.cos(math.radians(enc)), .42+.60*math.sin(math.radians(enc)))]
    C.add(junta(f).graus(rot).mover(x, y, z), "lencol", "ext", "ext"); a = math.radians(rot); r = .5*abs(math.sin(a))*2+.35; C.colide(x-(.95*abs(math.sin(a))+.32*abs(math.cos(a))), y-(.95*abs(math.cos(a))+.32*abs(math.sin(a))), z, x+(.95*abs(math.sin(a))+.32*abs(math.cos(a))), y+(.95*abs(math.cos(a))+.32*abs(math.sin(a))), z+.5)

def guardasol(C, x, y, z, r=1.25, h=2.35, seed=0):
    n = 8; ms = []
    for i in range(n):
        a0, a1 = 2*math.pi*i/n, 2*math.pi*(i+1)/n; t = np.linspace(0, 1, 7); u = np.linspace(0, 1, 5); T, U = np.meshgrid(t, u, indexing="ij"); A = a0+(a1-a0)*U; R = r*T*(1-.07*np.sin(U*math.pi)*T)
        P = np.stack([R*np.cos(A), R*np.sin(A), h+.42*(1-T**1.35)-.03*np.sin(U*math.pi)*T], -1).reshape(-1, 3); ms.append(suaviza(Malha(P, np.zeros_like(P), np.stack([T, U], -1).reshape(-1, 2), grade_idx(7, 5))))
        ms.append(quadri((r*math.cos(a0), r*math.sin(a0), h-.12), (r*math.cos(a1), r*math.sin(a1), h-.12), (r*math.cos(a1), r*math.sin(a1), h), (r*math.cos(a0), r*math.sin(a0), h), sub=.5))
    C.add(junta(ms).mover(x, y, z), "lona_clara", "ext", "ext"); C.add(junta([cilindro(.024, h+.45, 14).mover(x, y, z), cilindro(.25, .06, 28).mover(x, y, z)] + [reta((x, y, z+h-.35), (x+.62*r*math.cos(2*math.pi*i/n), y+.62*r*math.sin(2*math.pi*i/n), z+h+.16), .008, 6, 1) for i in range(n)]), "madeira_degrau", "ext", "ext"); C.colide(x-.2, y-.2, z, x+.2, y+.2, z+2)

def arandela(C, eixo, c, s, sinal, z, pot=10, zn="ext", cam="ext"):
    a, b = sorted((c, c+sinal*.07)); r = (a, s-.045, z-.09, b, s+.045, z+.09) if eixo == "x" else (s-.045, a, z-.09, s+.045, b, z+.09); C.add(cx(*r, .004, 1), "metal_preto", zn, cam)
    for d in (-1, 1):
        q = (a+.012, s-.032, z+d*.091-.001, b-.012, s+.032, z+d*.091+.001) if eixo == "x" else (s-.032, a+.012, z+d*.091-.001, s+.032, b-.012, z+d*.091+.001); C.add(cx(*q), "led_quente", zn, cam, "E")
        p = (c+sinal*.04, s, z+d*.10) if eixo == "x" else (s, c+sinal*.04, z+d*.10); C.luz(tipo="spot", pos=p, dire=(0, 0, d), ang=75, pot=pot, cor="quente", raio=.02, mist=.8)

def geladeira(C, x, y, z, w, d, zn, cam, rot=0):
    ms = [cx(0, 0, .02, w, d-.06, 1.84, .008, 2, .4)]; pt = [cx(.003, d-.055, .72, w/2-.003, d, 1.84, .008, 2, .3), cx(w/2+.003, d-.055, .72, w-.003, d, 1.84, .008, 2, .3), cx(.003, d-.055, .38, w-.003, d, .713, .008, 2, .3), cx(.003, d-.055, .03, w-.003, d, .373, .008, 2, .3)]
    px = [cx(w/2-.045, d+.02, .95, w/2-.028, d+.035, 1.55, .004, 1), cx(w/2+.028, d+.02, .95, w/2+.045, d+.035, 1.55, .004, 1)] + [cx(.12, d+.02, h, w-.12, d+.035, h+.017, .004, 1) for h in (.66, .32)]
    for L, mt in ((ms+pt, "inox"), (px, "aluminio")): C.add(junta(L).graus(rot).mover(x, y, z), mt, zn, cam)
    a = math.radians(rot); q = [(x+u*math.cos(a)-v*math.sin(a), y+u*math.sin(a)+v*math.cos(a)) for u in (0, w) for v in (0, d)]
    C.colide(min(p[0] for p in q), min(p[1] for p in q), z, max(p[0] for p in q), max(p[1] for p in q), z+1.84)


# =============================================================================== formas gerais (renders de referencia)
def fechada(P, UV=None):
    """Malha a partir de uma grade [n, k, 3] fechada em k e com pontas colapsadas; orienta as faces para fora pelo volume."""
    n, k = P.shape[:2]; q = P.reshape(-1, 3)
    if UV is None:
        du = np.concatenate([np.zeros((n, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1); dv = np.concatenate([np.zeros((1, k)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)], 0); UV = np.stack([du, dv], -1)
    m = Malha(q, np.zeros_like(q), UV.reshape(-1, 2), grade_idx(n, k)); a, b, c = [q[m.T[:, i]] for i in range(3)]
    if np.einsum("ij,ij->i", a, np.cross(b, c)).sum() < 0: m.T = m.T[:, ::-1]
    return suaviza(m)

def _sup(q, e): return np.sign(q)*np.abs(q)**(2/e)

def curva_suave(pts, n):
    """Catmull-Rom reamostrada em n+1 pontos."""
    p = np.array(pts, float); p = np.concatenate([2*p[:1]-p[1:2], p, 2*p[-1:]-p[-2:-1]]); R = []
    for i in range(1, len(p)-2):
        for t in np.linspace(0, 1, 12, endpoint=False): R.append(.5*((2*p[i])+(-p[i-1]+p[i+1])*t+(2*p[i-1]-5*p[i]+4*p[i+1]-p[i+2])*t*t+(-p[i-1]+3*p[i]-3*p[i+1]+p[i+2])*t**3))
    R.append(p[-2]); R = np.array(R); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=1))]); u = np.linspace(0, s[-1], n+1); return np.stack([np.interp(u, s, R[:, i]) for i in range(R.shape[1])], 1)

def varre_planta(pts, esp, z0, z1, e=3.0, nk=16, ponta=.10, tomba=0.0):
    """Parede macia: secao superelipse varrida por um caminho em planta. z0/z1: numero ou funcao de t (-1..1). tomba: inclinacao para fora (m/m)."""
    p = np.array(pts, float); n = len(p); t = np.linspace(-1, 1, n); g = np.gradient(p, axis=0); g /= np.linalg.norm(g, axis=1, keepdims=True); no = np.stack([g[:, 1], -g[:, 0]], 1)
    f = lambda z: np.array([z(q) for q in t]) if callable(z) else np.full(n, float(z)); a, b = f(z0), f(z1); w = np.clip((np.abs(t)-(1-ponta))/ponta, 0, 1); s = np.sqrt(np.maximum(1-w**2, 1e-6)); K = np.linspace(0, 2*math.pi, nk+1); P = np.zeros((n, nk+1, 3))
    for i in range(n):
        d = esp/2*_sup(np.cos(K), e)*s[i]; z = (a[i]+b[i])/2+(b[i]-a[i])/2*_sup(np.sin(K), e)*(.94+.06*s[i]); d = d+tomba*(z-a[i]); P[i, :, :2] = p[i]+no[i]*d[:, None]; P[i, :, 2] = z
    return fechada(P)

def arco(r, a, n=28, oval=(1, 1)):
    """Arco em planta aberto para +y; a = meia abertura em graus a partir das costas (-y)."""
    t = np.radians(np.linspace(-a, a, n+1)); return np.stack([r*np.sin(t)*oval[0], -r*np.cos(t)*oval[1]], 1)

def casca(perfil, larg, esp, conc=0.0, nt=20, nk=20, e=5.0):
    """Assento+encosto numa so casca: perfil [(y,z)] da frente para o topo; larg/conc: numero ou funcao de t (0..1)."""
    p = curva_suave(perfil, nt); g = np.gradient(p, axis=0); g /= np.linalg.norm(g, axis=1, keepdims=True); no = np.stack([g[:, 1], -g[:, 0]], 1); no *= np.sign(no[2, 1]) or 1; t = np.linspace(0, 1, nt+1); f = lambda z, q: z(q) if callable(z) else z
    K = np.linspace(0, 2*math.pi, nk+1); P = np.zeros((nt+1, nk+1, 3))
    for i in range(nt+1):
        s = math.sqrt(max(1-max(0, 1-t[i]/.06, 1-(1-t[i])/.06)**2, 1e-5)); u = _sup(np.cos(K), e); w = f(larg, t[i])*(1-.10*(1-s)); d = esp/2*_sup(np.sin(K), 2.4)*s+f(conc, t[i])*np.abs(u)**2.2
        P[i, :, 0] = u*w; P[i, :, 1] = p[i, 0]+no[i, 0]*d; P[i, :, 2] = p[i, 1]+no[i, 1]*d
    return fechada(P)

def superelipse(a, b, e=2.6, n=56):
    t = np.linspace(0, 2*math.pi, n+1)[:-1]; return np.stack([a*_sup(np.cos(t), e), b*_sup(np.sin(t), e)], 1)

def ret_arred(a, b, r, k=7):
    """Retangulo a x b (inteiro) de cantos r, anti-horario, com pontos intermediarios nos lados."""
    P = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for t in np.radians(np.linspace(a0, a0+90, k)): P.append((sx*(a/2-r)+r*math.cos(t), sy*(b/2-r)+r*math.sin(t)))
    Q = []
    for p, q in zip(P, P[1:]+P[:1]):
        m = max(1, int(math.dist(p, q)/.22)); Q += [(p[0]+(q[0]-p[0])*i/m, p[1]+(q[1]-p[1])*i/m) for i in range(m)]
    return np.array(Q)

def placa(ct, z0, z1, r=.008, aneis=(.0001, .22, .45, .68, .86), base=True):
    """Solido de contorno convexo com quina arredondada (tampos, bandejas, bases)."""
    ct = np.array(ct, float); c = np.concatenate([ct, ct[:1]]); g = np.roll(ct, -1, 0)-np.roll(ct, 1, 0); g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9); no = np.stack([g[:, 1], -g[:, 0]], 1); no = np.concatenate([no, no[:1]]); r = min(r, (z1-z0)/2.01); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); n = len(c); ms = []
    def grade(L, uvf, fl):
        P = np.concatenate([np.concatenate([q, np.full((n, 1), z)], 1) for q, z in L]); UV = np.concatenate([uvf(q, z) for q, z in L]); ms.append(Malha(P, np.zeros_like(P), UV, grade_idx(len(L), n, fl)))
    bo = [(c-no*(r*(1-math.sin(t))), r*(1-math.cos(t))) for t in np.linspace(0, math.pi/2, 4)]   # recuo, descida
    kx = .94*min(1, float((np.linalg.norm(c-no*r*2.2, axis=1)/np.maximum(np.linalg.norm(c, axis=1), 1e-9)).min())); aneis = [k*kx/max(aneis[-1], kx) for k in aneis]   # aneis internos nunca passam da quina (evita dobras)
    top = [(c*k, z1) for k in aneis]+[(c-no*r*2.2, z1)]+[(q, z1-d) for q, d in bo]; grade(top, lambda q, z: q.copy(), True)
    k = max(1, int((z1-z0-2*r)/.25)); grade([(c, z1-r-(z1-z0-2*r)*i/k) for i in range(k+1)], lambda q, z: np.stack([s, np.full(n, z)], 1), True)
    if base: grade([(q, z0+d) for q, d in bo[::-1]]+[(c-no*r*2.2, z0)]+[(c*k, z0) for k in aneis[::-1]], lambda q, z: q.copy(), True)
    m = suaviza(junta(ms)); t = m.T; a = m.P[t[:, 0]]; nf = np.cross(m.P[t[:, 1]]-a, m.P[t[:, 2]]-a); sg = (nf[:, 2]*np.sign(a[:, 2]-(z0+z1)/2)).sum()
    if sg < 0: m.T = m.T[:, ::-1]; m.N = -m.N
    return m

def amassa(m, amp, f, seed=0):
    """Ondulacoes suaves (couro e estofado usados)."""
    r = np.random.default_rng(seed).uniform(0, 6.28, 9); x, y, z = m.P.T; w = np.sin(x*f+r[0]+1.3*np.sin(y*f*.6+r[1]))+np.sin(y*f*1.2+r[2]+1.1*np.sin(z*f*.8+r[3]))+np.sin(z*f*1.1+r[4]+1.2*np.sin(x*f*.7+r[5]))+.6*np.sin((x+y)*f*2.1+r[6])*np.sin((z-x)*f*1.9+r[7]); m.P = m.P+m.N*(w*amp/3)[:, None]; return suaviza(m)

def poe_ms(C, ms, x, y, z, rot, zona, camada, col=None, esc=1.0):
    """Posiciona um dicionario {material: [Malhas]} montado em coordenadas locais."""
    lo, hi = np.full(3, 9e9), np.full(3, -9e9)
    for mt, L in ms.items():
        m = junta(L)
        if esc != 1: m.escala(esc)
        m.graus(rot).mover(x, y, z); C.add(m, mt, zona, camada); lo, hi = np.minimum(lo, m.P.min(0)), np.maximum(hi, m.P.max(0))
    if col is not False: C.colide(*lo, *hi)

# =============================================================================== revestimentos e marcenaria
def ripado(C, eixo, c, sinal, s0, s1, z0, z1, mat, zona, camada, passo=.045, w=.028, e=.025, fundo="fundo_ripado", atlas="A4"):
    """Painel ripado: fundo com lightmap + ripas em geometria."""
    C.ver(eixo, c+sinal*.004, sinal, box(s0, z0, s1, z1), fundo, zona, camada, atlas=atlas, dens=.5); n = max(1, int(round((s1-s0)/passo))); p = (s1-s0)/n; ms = []; a, b = sorted((c+sinal*.004, c+sinal*(.004+e)))
    for i in range(n):
        q = s0+i*p+(p-w)/2; ms.append(cx(a, q, z0, b, q+w, z1, .003, 1, .22, sem="l" if sinal > 0 else "r") if eixo == "x" else cx(q, a, z0, q+w, b, z1, .003, 1, .22, sem="t" if sinal > 0 else "f"))
    C.add(junta(ms), mat, zona, camada)

def vao_vidro(C, eixo, c, sinal, s0, s1, z0, z1, n, zona, camada, mat="vidro_bronze", mold="bronze", e=.028, w=.026):
    """Portas de vidro com moldura metalica: n folhas."""
    L = (s1-s0)/n; ms = []; cc = lambda a, b, u, v: cx(min(c, c+sinal*e), a, u, max(c, c+sinal*e), b, v, .002, 1, .4) if eixo == "x" else cx(a, min(c, c+sinal*e), u, b, max(c, c+sinal*e), v, .002, 1, .4)
    for i in range(n):
        a, b = s0+i*L+.0015, s0+(i+1)*L-.0015; ms += [cc(a, a+w, z0, z1), cc(b-w, b, z0, z1), cc(a+w, b-w, z0, z0+w), cc(a+w, b-w, z1-w, z1)]; q = c+sinal*e*.5; h = (z0+z1)/2; k = b-w/2 if i % 2 == 0 else a+w/2
        p = [(q, a+w, z0+w), (q, b-w, z0+w), (q, b-w, z1-w), (q, a+w, z1-w)] if eixo == "x" else [(b-w, q, z0+w), (a+w, q, z0+w), (a+w, q, z1-w), (b-w, q, z1-w)]
        if sinal < 0: p = [p[1], p[0], p[3], p[2]]
        C.add(quadri(*p), mat, zona, camada, "G"); g = c+sinal*(e+.018); ms.append(cx(min(c+sinal*e, g), k-.005, h-.16, max(c+sinal*e, g), k+.005, h+.16, .002, 1) if eixo == "x" else cx(k-.005, min(c+sinal*e, g), h-.16, k+.005, max(c+sinal*e, g), h+.16, .002, 1))
    C.add(junta(ms), mold, zona, camada)

def prateleira(C, x0, y0, x1, y1, z, e, mat, zona, camada, sem=""):
    C.cubo(x0, y0, z, x1, y1, z+e, mat, zona, camada, sem=sem, dens=.9)

def rasgo(C, pts, z, zona, camada, larg=.045, pot=9, cor="neutra"):
    """Perfil de LED embutido no forro ao longo de uma polilinha ortogonal."""
    for (xa, ya), (xb, yb) in zip(pts[:-1], pts[1:]):
        h = larg/2; x0, x1, y0, y1 = min(xa, xb)-h, max(xa, xb)+h, min(ya, yb)-h, max(ya, yb)+h; C.add(cx(x0, y0, z-.004, x1, y1, z-.0005, sub=.4), "led_neutro", zona, camada, "E"); C.luz(tipo="area", pos=((x0+x1)/2, (y0+y1)/2, z-.008), tam=(x1-x0, y1-y0), pot=pot*max(x1-x0, y1-y0), cor=cor, dire=(0, 0, -1))

def cortina_laco(C, eixo, s0, s1, lado, c, z0, z1, zona, camada, seed=0, mat="cortina", zl=None, onda=.10, amp=.034, varao=True):
    """Cortina presa por abracadeira: o pano se recolhe para 'lado' (-1: s0, +1: s1) na altura zl."""
    n = max(8, int((s1-s0)/onda*8)); s = np.linspace(s0, s1, n+1); v = np.linspace(0, 1, 23); S, V = np.meshgrid(s, v, indexing="ij"); f = np.random.default_rng(seed).uniform(0, 6.28, 4); Z = z0+(z1-z0)*V; zl = zl or z0+1.05; st = s0+.04 if lado < 0 else s1-.04
    k = np.where(Z > zl, .30+.70*np.clip((Z-zl)/(z1-zl), 0, 1)**.62, .30+.34*np.clip((zl-Z)/(zl-z0), 0, 1)**.55); Q = st+(S-st)*k; A = amp*(1+.35*(1-k))*(np.sin(S/onda*2*math.pi+.5*np.sin(S*3+f[0]))+.18*np.sin(S*9+f[1]+V*1.5))
    P = np.stack([Q, c+A, Z], -1) if eixo == "y" else np.stack([c+A, Q, Z], -1); m = suaviza(Malha(P.reshape(-1, 3), np.zeros((P.size//3, 3)), np.stack([S*1.6, Z], -1).reshape(-1, 2), grade_idx(n+1, 23))); C.add(m, mat, zona, camada)
    w = (s1-s0)*.30; a = np.linspace(0, 2*math.pi, 21); sc = st+(1 if lado < 0 else -1)*(w/2-.02); an = np.stack([sc+(w/2+.022)*np.cos(a), c+(amp*1.3+.02)*np.sin(a), zl+.02+.035*np.cos(a)*(-lado)], 1)
    if eixo == "x": an = an[:, [1, 0, 2]]
    R = np.stack([an+np.array([0, 0, h]) for h in (-.032, .032)], 1); R = R.reshape(-1, 3); C.add(suaviza(Malha(R, np.zeros_like(R), np.stack([np.repeat(a*.1, 2), np.tile([0, .06], 21)], 1), grade_idx(21, 2, eixo == "x"))), mat, zona, camada)
    if varao: trilho(C, eixo, s0, s1, c, z1, zona, camada)

def trilho(C, eixo, s0, s1, c, z, zona, camada):
    a, b = ((s0, c-.018, z), (s1, c+.018, z+.015)) if eixo == "y" else ((c-.018, s0, z), (c+.018, s1, z+.015)); C.add(cx(*a, *b), "laca_branca", zona, camada)

# =============================================================================== estofados e cadeiras
def poltrona_redonda(C, x, y, z, rot, zona, camada, mat="tecido_claro"):
    """Poltrona envolvente em boucle, frente em +y local."""
    enc = varre_planta(arco(.315, 128, 34, (1.05, 1.0)), .15, .10, lambda t: .74-.17*abs(t)**2.2, 2.6, 18, .16, .05); ass = placa(superelipse(.30, .33, 2.3, 40), .14, .43, .075); ass.mover(0, .06, 0); ass.P[:, 2] += .02*np.exp(-((ass.P[:, 0]/.2)**2+((ass.P[:, 1]-.06)/.2)**2))*(ass.P[:, 2] > .35); suaviza(ass)
    fr = placa(superelipse(.34, .34, 2.4, 36), .10, .30, .06).mover(0, .05, 0); pe = [caixa(.05, .05, .11, .006, 1).mover(sx*.22, sy*.20+.04, 0) for sx in (-1, 1) for sy in (-1, 1)]+[caixa(.03, .42, .02, .004, 1).mover(sx*.22, .04, .10) for sx in (-1, 1)]
    poe_ms(C, {mat: [enc, ass, fr], "metal_preto": pe}, x, y, z, rot, zona, camada)

def cadeira_couro(C, x, y, z, rot, zona, camada, mat="couro_caramelo", pe="freijo"):
    """Cadeira de concha em couro com pes de madeira (jantar). Frente em +y."""
    s = casca([(.235, .452), (.12, .458), (-.02, .447), (-.14, .447), (-.212, .50), (-.245, .62), (-.285, .85)], lambda t: .232-.035*math.exp(-((t-.60)/.13)**2)+.0*t, .030, lambda t: .012+.030*max(0, min(1, (t-.45)/.3)), 24, 22)
    L = []; f = [((-.19, .17), (-.215, .215)), ((.19, .17), (.215, .215)), ((-.175, -.13), (-.205, -.235)), ((.175, -.13), (.205, -.235))]
    for (a, b), (c, d) in f: L.append(cilindro(.0125, .438, 10, False, .44, .0185).rot(0)); q = L[-1].P[:, 2:3]/.438; L[-1].P[:, :2] += np.array([c, d])*(1-q)+np.array([a, b])*q
    L += [caixa(.36, .022, .038, .005, 1).mover(0, .165, .392), caixa(.33, .022, .038, .005, 1).mover(0, -.135, .392), caixa(.022, .32, .038, .005, 1).mover(-.18, .015, .392), caixa(.022, .32, .038, .005, 1).mover(.18, .015, .392), reta((-.207, .20, .19), (-.196, -.195, .19), .009, 8), reta((.207, .20, .19), (.196, -.195, .19), .009, 8), reta((-.20, 0, .19), (.20, 0, .19), .009, 8)]
    poe_ms(C, {mat: [s], pe: L}, x, y, z, rot, zona, camada)

def cadeira_concha(C, x, y, z, rot, zona, camada, mat="tecido_greige", pe="freijo"):
    """Cadeira estofada envolvente (mesa gourmet)."""
    enc = varre_planta(arco(.245, 118, 30, (1.04, 1.0)), .048, .40, lambda t: .81-.17*abs(t)**2.4, 2.8, 16, .12, .10); ass = placa(superelipse(.245, .25, 2.5, 40), .375, .485, .038).mover(0, .015, 0); L = []
    for sx in (-1, 1):
        for sy in (-1, 1): m = cilindro(.0095, .40, 10, True, .4, .017); q = m.P[:, 2:3]/.40; m.P[:, :2] += np.array([sx*.225, sy*.225])*(1-q)+np.array([sx*.165, sy*.165])*q; L.append(m)
    poe_ms(C, {mat: [enc, ass], pe: L}, x, y, z, rot, zona, camada)

def cadeira_palhinha(C, x, y, z, rot, zona, camada, est="tecido_greige", mad="carvalho_claro"):
    """Cadeira com encosto curvo de palhinha."""
    a = np.radians(np.linspace(-62, 62, 13)); R = .25; bx = lambda t, h: (R*np.sin(t)*1.0, .05-R*np.cos(t)-.10*(h-.45), h); topo = [bx(t, .815-.012*abs(t)) for t in a]; bai = [bx(t, .555) for t in a]
    T = np.linspace(a[0], a[-1], 13); H = np.linspace(.56, .81, 5); TT, HH = np.meshgrid(T, H, indexing="ij"); P = np.stack(bx(TT, HH), -1).reshape(-1, 3); pan = suaviza(Malha(P, np.zeros_like(P), np.stack([TT*R, HH], -1).reshape(-1, 2), grade_idx(13, 5)))
    qu = tubo(topo+[bx(a[-1], h) for h in (.76, .68, .60)]+bai[::-1]+[bx(a[0], h) for h in (.60, .68, .76)], .0125, 8, fechado=True)
    F = [qu]+[tubo([(sx*.19, -.20, 0), (sx*.195, -.175, .28), (sx*.205, -.10, .46), bx(math.radians(sx*55), .58)], .0125, 8) for sx in (-1, 1)]+[reta((sx*.20, .20, 0), (sx*.185, .17, .44), .0125, 8) for sx in (-1, 1)]+[reta((-.19, .172, .41), (.19, .172, .41), .010, 8), reta((-.195, -.15, .41), (.195, -.15, .41), .010, 8)]+[reta((sx*.19, .172, .41), (sx*.197, -.15, .41), .010, 8) for sx in (-1, 1)]
    poe_ms(C, {est: [placa(superelipse(.225, .225, 3.2, 36), .425, .485, .022).mover(0, .02, 0)], mad: F, "palhinha": [pan]}, x, y, z, rot, zona, camada)

def banqueta(C, x, y, z, rot, zona, camada, mad="carvalho_claro"):
    s = casca([(.17, .655), (.05, .662), (-.08, .66), (-.150, .70), (-.185, .845)], lambda t: .205+.012*t, .020, lambda t: .004+.030*max(0, min(1, (t-.45)/.3)), 18, 20); L = []
    for sx in (-1, 1):
        for sy in (-1, 1): m = cilindro(.0125, .65, 10, True, .65, .017); q = m.P[:, 2:3]/.65; m.P[:, :2] += np.array([sx*.205, sy*.20])*(1-q)+np.array([sx*.12, sy*.11])*q; L.append(m)
    p = lambda sx, sy, h: (sx*(.205-.085*h/.65), sy*(.20-.09*h/.65), h); L += [reta(p(-1, 1, .24), p(1, 1, .24), .009, 8), reta(p(-1, -1, .24), p(1, -1, .24), .009, 8), reta(p(-1, -1, .33), p(-1, 1, .33), .009, 8), reta(p(1, -1, .33), p(1, 1, .33), .009, 8)]
    poe_ms(C, {mad: [s]+L}, x, y, z, rot, zona, camada)

def poltrona_madeira(C, x, y, z, rot, zona, camada, alm=True, mad="freijo"):
    """Poltrona de varanda: estrutura de madeira macica e almofadas soltas."""
    F = []
    for s in (-1, 1): F += [caixa(.045, .055, .60, .010, 2, .3).mover(s*.365, .33, 0), caixa(.045, .055, .56, .010, 2, .3).mover(s*.365, -.33, 0), junta([caixa(.060, .80, .032, .012, 2, .3)]).graus(4, "x").mover(s*.365, .0, .585), caixa(.032, .62, .06, .006, 1, .3).mover(s*.365, 0, .20), junta([caixa(.032, .045, .58, .008, 1, .3)]).graus(14, "x").mover(s*.33, -.30, .24)]
    F += [caixa(.70, .032, .07, .006, 1, .3).mover(0, .33, .19), caixa(.70, .032, .07, .006, 1, .3).mover(0, -.31, .19)]+[caixa(.66, .024, .06, .006, 1, .3).graus(14, "x").mover(0, -.30-.25*(h-.24)-.02, h) for h in (.52, .64, .755)]+[caixa(.68, .06, .016, .003, 1, .35).mover(0, py, .235) for py in (-.2, -.07, .06, .19)]
    A = [amassa(caixa(.66, .66, .17, .06, 3, .10, (.004, .004, .022)).mover(0, .015, .25), .006, 9, 1), amassa(caixa(.64, .17, .47, .065, 3, .10, (0, .035, .01)), .006, 9, 2).graus(15, "x").mover(0, -.215, .41)]; ms = {mad: F, "tecido_claro": A}
    if alm: ms["tecido_rose"] = [almofada(.42, .42, .15).graus(68, "x").graus(8).mover(.10, -.04, .60)]
    poe_ms(C, ms, x, y, z, rot, zona, camada)

def sofa_couro(C, x0, x1, y0, y1, z, zona, camada, chaise=1.05, prof_ch=1.72, mat="couro_bege", nmod=3):
    """Sofa de couro voltado para -x (encosto em x1), com chaise no lado de y0."""
    L = (y1-y0-chaise)/nmod; S = []; f = lambda a, b, c, d, e, g, r, pf, sd, sb=.085: S.append(amassa(cx(a, b, c, d, e, g, r, 4, sb, pf), .0065, 8.5, sd)); sb = .085
    if chaise: f(x1-prof_ch, y0, z+.05, x1-.02, y0+chaise-.004, z+.43, .085, (.004, .003, .020), 1)
    else: f(x0+.05, y0-.17, z+.06, x1, y0+.004, z+.60, .075, (.003, .012, .006), 31)
    for i in range(nmod): f(x0, y0+chaise+i*L+.004, z+.05, x1-.02, y0+chaise+(i+1)*L-.004, z+.43, .085, (.004, .003, .020), 2+i)
    q = ([y0+.30, y0+chaise] if chaise else [y0])+[y0+chaise+(i+1)*L for i in range(nmod)]
    for i, (a, b) in enumerate(zip(q[:-1], q[1:])): f(x1-.24, a+.004, z+.10, x1, b-.004, z+.70, .095, (.012, .002, .006), 10+i)
    for i, (a, b) in enumerate(zip(q[1:-1], q[2:]) if chaise else zip(q[:-1], q[1:])):   # almofadas roladas sobre o encosto
        m = amassa(caixa(.22, b-a-.03, .40, .10, 4, .085, (.02, .004, .012)), .006, 9, 20+i).graus(-10, "y").mover(x1-.30, (a+b)/2, z+.42); S.append(m)
    f(x0+.05, y1-.004, z+.06, x1, y1+.17, z+.60, .075, (.003, .012, .006), 30); C.add(junta(S), mat, zona, camada); C.add(junta([caixa(.05, .05, .06).mover(a, b, z) for a in (x0+.10, x1-.10) for b in (y0+.1, (y0+y1)/2, y1+.05)]), "metal_preto", zona, camada)
    C.colide(x0, y0-(0 if chaise else .17), z, x1, y1+.17, z+.7)
    if chaise: C.colide(x1-prof_ch, y0, z, x1, y0+chaise, z+.7)

def franjas(borda, comp, r, passo=.016):
    """Franjas penduradas numa borda (lista de pontos)."""
    b = np.array(borda); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(b, axis=0), axis=1))]); u = np.arange(.004, s[-1], passo); P = np.stack([np.interp(u, s, b[:, i]) for i in range(3)], 1); ms = []
    for p in P:
        d = np.array([r.uniform(-.012, .012), r.uniform(-.012, .012), -comp*r.uniform(.8, 1.1)]); w = .0022; q = np.array([p+[-w, 0, .004], p+[w, 0, .004], p+d+[w*.7, 0, 0], p+d-[w*.7, 0, 0], p+[0, -w, .004], p+[0, w, .004], p+d+[0, w*.7, 0], p+d-[0, w*.7, 0]]); n = np.tile([[0, -.7, .7]], (8, 1)); ms.append(Malha(q, n, q[:, :2]*4, [[0, 1, 2], [0, 2, 3], [4, 5, 6], [4, 6, 7], [2, 1, 0], [3, 2, 0], [6, 5, 4], [7, 6, 4]]))
    return junta(ms)

def cama_alada(C, x, y, w, l, rot, zona, camada, z, est="tecido_greige", manta="manta", seed=0, alt=1.12, rose=True):
    """Cama com cabeceira estofada de abas, edredom claro, manta com franjas. Cabeceira em -x local."""
    r = np.random.default_rng(seed+50); ps = []; hw = w/2+.045
    cam = curva_suave([(.23, -hw-.005), (.13, -hw-.012), (.045, -hw+.015), (.035, -hw+.12), (.035, 0), (.035, hw-.12), (.045, hw-.015), (.13, hw+.012), (.23, hw+.005)], 44); ps.append((varre_planta(cam[::-1], .085, lambda t: .12+.42*max(0, abs(t)-.82)/.18, lambda t: alt-.02*abs(t), 3.4, 18, .06), est))
    ps.append((caixa(l-.10, w+.03, .25, .03, 3, .22).mover(l/2+.05, 0, .05), est)); ps.append((caixa(l-.14, w-.03, .25, .06, 3, .22).mover(l/2+.02, 0, .30), "lencol"))
    ed = pano(l-.58, w-.02, .27, .006, .05, .05, seed, (0, 1, 1, 1)); ed.mover(.56+(l-.58)/2, 0, .575); ps.append((ed, "lencol")); ps.append((caixa(.34, w+.07, .05, .024, 3, .10, (0, 0, .010)).mover(.68, 0, .565), "lencol"))
    cw, cl = .60, w-.02; g = pano(cw, cl, .30, .013, .040, .045, seed+3, (0, 0, 1, 1)); X = g.P; sk = .16*(1 if seed % 2 else -1); ns = int(cw/.040)+1; nt = len(X)//ns; G = X.reshape(ns, nt, 3)
    G[:, :, 0] += sk*G[:, :, 1]+.030*np.sin(G[:, :, 1]*5+seed); G[:, :, 2] += .012*np.sin(G[:, :, 0]*26+G[:, :, 1]*4)*(np.abs(G[:, :, 1]) < cl/2); cima = np.abs(G[:, :, 1]) < cl/2-.03; G[:, :, 2] = np.where(cima, np.maximum(G[:, :, 2], -.004)*.8, G[:, :, 2]); G[:, :, 1] *= 1.02; g.P = G.reshape(-1, 3); suaviza(g)
    for m in (g, franjas(G[:, 0], .07, r), franjas(G[:, -1], .07, r)): m.mover(l-.66, 0, .616); ps.append((m, manta))
    n = 2 if w > 1.2 else 1
    for i in range(n):
        yy = (i-(n-1)/2)*(w/2); ps.append((almofada(.46, .66 if n == 2 else .62, .19).graus(-60, "y").graus(r.uniform(-4, 4)).mover(.20, yy, .73), "lencol")); ps.append((almofada(.46, .60 if n == 2 else .56, .18).graus(-52, "y").graus(r.uniform(-6, 6)).mover(.36, yy*.96, .71), "tecido_claro"))
    for yy, mt, t in (((-.26, "tecido_grafite", 10), (.24, "tecido_rose" if rose else manta, -9)) if n == 2 else ((0, "tecido_grafite", 5),)): ps.append((almofada(.40, .42, .15).graus(-50, "y").graus(t).mover(.52, yy, .69), mt))
    for m, mt_ in ps: C.add(m.graus(rot).mover(x, y, z), mt_, zona, camada)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot)); q = [(x+a*c-b*s, y+a*s+b*c) for a in (0, l) for b in (-w/2, w/2)]; C.colide(min(p[0] for p in q), min(p[1] for p in q), z, max(p[0] for p in q), max(p[1] for p in q), z+.6)

def criado(C, eixo, x0, y0, x1, y1, z, frente, zona, camada, mat="laca_fendi", topo="nogueira"):
    """Mesa de cabeceira de duas gavetas com tampo rebaixado."""
    C.cubo(x0, y0, z+.03, x1, y1, z+.46, mat, zona, camada, sem="c", dens=1.2, mats={"c": topo}); C.hor(box(x0+.015, y0+.015, x1-.015, y1-.015), z+.44, True, topo, zona, camada, atlas="A4", dens=1.2); ms = [cx(x0, y0, z+.46, x1, y0+.015, z+.50), cx(x0, y1-.015, z+.46, x1, y1, z+.50), cx(x0, y0, z+.46, x0+.015, y1, z+.50), cx(x1-.015, y0, z+.46, x1, y1, z+.50)]; C.add(junta(ms), mat, zona, camada)
    for h in (.235, .445): r = {"x+": (x1, y0+.01, z+h, x1+.004, y1-.01, z+h+.010), "x-": (x0-.004, y0+.01, z+h, x0, y1-.01, z+h+.010), "y+": (x0+.01, y1, z+h, x1-.01, y1+.004, z+h+.010), "y-": (x0+.01, y0-.004, z+h, x1-.01, y0, z+h+.010)}[frente]; C.add(cx(*r), "bronze", zona, camada)
    C.colide(x0, y0, z, x1, y1, z+.5)

# =============================================================================== luminarias
def spot(C, x, y, z, zona, camada, pot=14, ang=95, cor="quente", mist=.7):
    spot_quadrado(C, x, y, z, zona, camada, pot, ang, mist)

def pendente_tubo(C, x, y, ztopo, zb, zona, camada, pot=6):
    """Pendente tubular preto com ponta de cobre; zb = cota da boca."""
    C.add(junta([cilindro(.026, .24, 18).mover(x, y, zb+.055), reta((x, y, zb+.29), (x, y, ztopo), .0025, 5, 1), cilindro(.035, .02, 18).mover(x, y, ztopo-.02)]), "metal_preto", zona, camada); C.add(cilindro(.0262, .055, 18, False).mover(x, y, zb), "cobre", zona, camada); C.add(disco(.021, 14).graus(180, "x").mover(x, y, zb+.006), "led_quente", zona, camada, "E"); C.luz(tipo="spot", pos=(x, y, zb-.01), ang=100, pot=pot, cor="quente", raio=.02)

def pendente_rattan(C, x, y, ztopo, zb, zona, camada, r=.20, h=.24, pot=12):
    """Cupula trancada em fibra natural."""
    R = lambda s: r*(np.sin(np.pi*(.12+.50*(1-s)**.8))+.0*s)/math.sin(math.pi*.62); ms = []; s = np.linspace(0, 1, 9); f = lambda q: r*(1-.0*q)*np.sqrt(np.clip(1-(q*.93)**2.1, .02, 1))*(1-.12*np.clip(.25-q, 0, 1)*4*.5)
    for d in (-1, 1):
        for k in range(26): th = 2*math.pi*k/26+d*1.15*s; rr = f(s); ms.append(tubo(np.stack([rr*np.cos(th), rr*np.sin(th), h*s], 1), .0034, 4, False))
    for q, e in ((0, .007), (.5, .0035), (.995, .006)): a = np.linspace(0, 2*math.pi, 25)[:-1]; rr = f(np.array([q]))[0]; ms.append(tubo(np.stack([rr*np.cos(a), rr*np.sin(a), np.full(24, h*q)], 1), e, 6, fechado=True))
    C.add(junta(ms).mover(x, y, zb), "rattan", zona, camada); C.add(junta([reta((x, y, zb+h-.02), (x, y, ztopo), .003, 5, 1), cilindro(.022, .07, 14).mover(x, y, zb+h-.07), cilindro(.05, .02, 18).mover(x, y, ztopo-.02)]), "metal_preto", zona, camada); C.add(esfera(.034, 14, 9).mover(x, y, zb+h-.10), "led_quente", zona, camada, "E"); C.luz(tipo="ponto", pos=(x, y, zb+h-.12), pot=pot, cor="quente", raio=.05)

def pendente_globos(C, x, y, ztopo, zb, zona, camada, eixo="x", pot=6):
    """Haste dourada com tres globos opalinos."""
    a = 0 if eixo == "x" else 90; T = [reta((0, 0, .02), (0, 0, ztopo-zb), .007, 10, 1), cilindro(.05, .02, 24).mover(0, 0, ztopo-zb-.02), reta((-.42, 0, .02), (.42, 0, .02), .008, 10), cilindro(.016, .24, 16).mover(0, 0, -.10)]; G = []
    for q, h in ((-.38, -.085), (.30, -.085), (.02, -.21)): G.append((q, h)); T.append(cilindro(.022, .022, 16).mover(q, 0, h+.055))
    C.add(junta(T).graus(a).mover(x, y, zb), "latao", zona, camada)
    for q, h in G:
        p = (x+(q if eixo == "x" else 0), y+(0 if eixo == "x" else q), zb+h); C.add(esfera(.068, 22, 14).mover(*p), "globo", zona, camada, "E"); C.luz(tipo="ponto", pos=p, pot=pot, cor="quente", raio=.068)

def pendente_u(C, x, y, ztopo, zb, zona, camada, rot=0, pot=5):
    """Pendente de cabeceira: globo de vidro ambar e aro em U cromado."""
    h = .40; g = .072; pts = [(-.05, 0, h*.62), (-.05, 0, .07)]+[(-.05*math.cos(t), 0, .07-.055*math.sin(t)) for t in np.linspace(0, math.pi, 9)[1:-1]]+[(.05, 0, .07), (.05, 0, h+.05)]; pts = [np.array(p) for p in pts]; C.add(junta([tubo(pts, .0065, 10), tubo([(.05, 0, h+.05), (.046, 0, h+.10), (.02, 0, h+.125), (0, 0, h+.13)], .0065, 10)]).graus(rot).mover(x, y, zb), "cromado", zona, camada)
    c = (x, y, zb+h+.03); C.add(junta([reta((x, y, zb+h+.12), (x, y, ztopo), .002, 5, 1), cilindro(.03, .015, 16).mover(x, y, ztopo-.015), cilindro(.012, .03, 10).mover(x, y, zb+h+.10)]), "metal_preto", zona, camada); C.add(esfera(g, 24, 16).mover(*c), "vidro_bronze", zona, camada, "G"); C.add(esfera(.030, 16, 10).mover(*c), "led_quente", zona, camada, "E"); C.luz(tipo="ponto", pos=c, pot=pot, cor="quente", raio=.03)

def arandela_disco(C, eixo, c, s, sinal, z, zona, camada, pot=5):
    """Arandela redonda com halo de luz."""
    g = 90 if eixo == "x" else -90; o = (lambda m, d: m.graus(sinal*90, "y").mover(c+sinal*d, s, z)) if eixo == "x" else (lambda m, d: m.graus(-sinal*90, "x").mover(s, c+sinal*d, z)); C.add(o(torno([(.0001, .0), (.085, .0), (.085, .010), (.0001, .012)], 32, False), 0), "latao", zona, camada); C.add(o(disco(.072, 32, .034), .0135), "led_quente", zona, camada, "E"); C.add(o(torno([(.0001, .0), (.034, .0), (.034, .030), (.030, .034), (.0001, .034)], 24), .012), "nogueira", zona, camada)
    p = (c+sinal*.07, s, z) if eixo == "x" else (s, c+sinal*.07, z); C.luz(tipo="ponto", pos=p, pot=pot, cor="quente", raio=.05)

# =============================================================================== cozinha, louca e objetos
def cooktop(C, x, y, z, rot, zona, camada, w=.86, d=.50):
    """Cooktop a gas de 5 bocas sobre vidro preto; botoes em -y local."""
    M, B = [], []
    for dx, dy, r in ((-.30, -.11, .036), (-.30, .13, .036), (.30, -.11, .036), (.30, .13, .036), (0, .03, .052)):
        M.append(torno([(r*1.25, 0), (r*1.25, .006), (r, .008), (r, .016), (r*.9, .020), (.0001, .021)], 18, False).mover(dx, dy, .008)); k = r+.055
        for a in range(4): B.append(junta([caixa(k-.012, .008, .008, .0015, 1).mover((k+.012)/2, 0, .032), caixa(.008, .008, .032).mover(k, 0, 0)]).graus(a*90+45).mover(dx, dy, .008))
        B.append(tubo([(dx+k*math.cos(t), dy+k*math.sin(t), .040) for t in np.linspace(0, 2*math.pi, 21)[:-1]], .004, 5, fechado=True) if r > .04 else junta([caixa(2*k*.72, .006, .008).mover(dx, dy+s*k*.71, .036) for s in (-1, 1)]+[caixa(.006, 2*k*.72, .008).mover(dx+s*k*.71, dy, .036) for s in (-1, 1)]))
    K = [torno([(.016, 0), (.016, .018), (.013, .022), (.0001, .022)], 14).mover(-.12+i*.06, -.205, .008) for i in range(5)]; poe_ms(C, {"tela_preta": [placa(ret_arred(w, d, .015), 0, .008, .002)], "metal_preto": M+B, "cromado": K}, x, y, z, rot, zona, camada, False)

def panela(C, x, y, z, rot, zona, camada, mat="ceramica_petroleo", esc=1.0):
    tr = {"pot_enamel_01": mat}; ps = acervo.pega(["pot_enamel_01_base"]); h = max(m.P[:, 2].max() for _, m in ps)*esc
    poe(C, "pot_enamel_01_base", x, y, z, rot, zona, camada, esc, False, tr); poe(C, "pot_enamel_01_lid", x, y, z+h*.93, rot, zona, camada, esc, False, tr)

def livro(C, x, y, z, rot, zona, camada, w=.17, l=.24, h=.028, mat="papel", capa="laca_grafite"):
    poe_ms(C, {capa: [caixa(w, l, .003), caixa(w, l, .003).mover(0, 0, h-.003), caixa(.003, l, h).mover(-w/2, 0, 0)], mat: [caixa(w-.008, l-.008, h-.006).mover(0, 0, .003)]}, x, y, z, rot, zona, camada, False)

def livro_aberto(C, x, y, z, rot, zona, camada):
    t = np.linspace(-1, 1, 21); s = np.linspace(-.12, .12, 5); T, S = np.meshgrid(t, s, indexing="ij"); Z = .010+.022*np.abs(np.sin(np.abs(T)*math.pi*.85))**.8*np.exp(-np.abs(T)*1.1)*1.6; P = np.stack([T*.165, S, Z], -1).reshape(-1, 3); poe_ms(C, {"papel": [suaviza(Malha(P, np.zeros_like(P), P[:, :2].copy(), grade_idx(21, 5))), caixa(.33, .24, .009).mover(0, 0, .001)]}, x, y, z, rot, zona, camada, False)

def caneca(C, x, y, z, zona, camada, r=.040, h=.085, mat="ceramica_crua", rot=0, base="nogueira"):
    poe_ms(C, {mat: [torno([(r*.9, h*.42), (r, h*.6), (r, h), (r*.92, h), (r*.88, h*.3), (.0001, h*.26)], 22), tubo([(r*.95, 0, h*.82), (r*1.45, 0, h*.76), (r*1.5, 0, h*.45), (r*.95, 0, h*.35)], .006, 7)], base: [torno([(.0001, 0), (r*.82, 0), (r*.9, h*.08), (r*.92, h*.42)], 22)]}, x, y, z, rot, zona, camada, False)

def taca(C, x, y, z, zona, camada, cheia=False, e=1.0):
    """Taca de vinho em vidro."""
    C.add(torno([(.0001, 0), (.032*e, .002), (.006*e, .010), (.0035*e, .02), (.0035*e, .085*e), (.012*e, .095*e), (.034*e, .125*e), (.040*e, .155*e), (.031*e, .205*e)], 14).mover(x, y, z), "vidro_box", zona, camada, "G")
    if cheia: C.add(torno([(.0001, .100*e), (.014*e, .102*e), (.032*e, .126*e), (.036*e, .140*e), (.0001, .1405*e)], 14).mover(x, y, z), "vinho", zona, camada)

def garrafa(C, x, y, z, zona, camada, mat="vinho", rotulo="papel"):
    C.add(torno([(.0001, 0), (.036, 0), (.037, .01), (.037, .19), (.030, .215), (.0145, .245), (.0145, .30), (.0001, .30)], 18).mover(x, y, z), mat, zona, camada); C.add(cilindro(.0374, .075, 18, False).mover(x, y, z+.07), rotulo, zona, camada)

def vaso_perfil(C, x, y, z, perfil, mat, zona, camada, n=28, e=1.0):
    """Vaso de revolucao de parede fina a partir do perfil externo."""
    p = [(r*e, h*e) for r, h in perfil]; dentro = [(max(r-.006, .004), h) for r, h in p[::-1][:3]]; C.add(torno([(.0001, p[0][1])]+p+dentro, n).mover(x, y, z), mat, zona, camada)

AMBAR = [(.028, 0), (.050, .018), (.058, .045), (.050, .075), (.026, .098), (.026, .108), (.050, .128), (.060, .155), (.062, .185), (.058, .188)]
ANFORA = [(.045, 0), (.062, .06), (.075, .16), (.072, .24), (.050, .31), (.030, .35), (.028, .39), (.040, .42)]
GARRAFAO = [(.05, 0), (.085, .03), (.10, .10), (.085, .17), (.045, .20), (.030, .23), (.032, .26)]
CILINDRO = [(.055, 0), (.060, .01), (.060, .22), (.056, .235)]

def ramos(C, x, y, z, zona, camada, n=9, h=.34, folha=.030, mat="folha_seca", seed=0, abre=.45, esp=11):
    """Arranjo de ramos com folhas arredondadas (eucalipto)."""
    r = np.random.default_rng(seed); H, F = [], []
    for i in range(n):
        a = i*2.39996+r.uniform(-.4, .4); ab = abre*r.uniform(.35, 1); hh = h*r.uniform(.65, 1.1); t = np.linspace(0, 1, 6); c = np.stack([math.cos(a)*ab*hh*t**1.6, math.sin(a)*ab*hh*t**1.6, hh*t], 1); H.append(tubo(c, .0018, 4, False))
        for k in range(esp):
            s = .28+.72*k/(esp-1); p = np.array([np.interp(s, t, c[:, j]) for j in range(3)]); g = folha*r.uniform(.7, 1.15)*(1.15-.45*s); q = a+(1 if k % 2 else -1)*1.3+r.uniform(-.5, .5); m = disco(g/2, 7); m.P[:, 0] *= 1.25; m.P[:, 0] += g*.55; m.P[:, 2] += .25*m.P[:, 0]; m.graus(-r.uniform(5, 60), "y").rot(q).mover(*p); F.append(suaviza(m))
    C.add(junta(H), "tronco", zona, camada); C.add(junta(F).mover(0, 0, 0), mat, zona, camada) if False else None
    J = junta(F); K = J.copia(); K.T = K.T[:, ::-1]; K.N = -K.N; C.livres[-1][0].mover(x, y, z); C.add(junta([J, K]).mover(x, y, z), mat, zona, camada)

def pendurada(C, x, y, z, zona, camada, larg=.42, prof=.20, comp=.95, n=46, seed=0, mat="folha", folha=.055):
    """Planta pendente (jiboia): fios que caem da borda com folhas em coracao."""
    r = np.random.default_rng(seed); F = []; H = []; base = np.array([[0, 0, 0], [.35, .32, .06], [.62, .24, .05], [1, 0, -.02], [.62, -.24, .05], [.35, -.32, .06], [.5, 0, 0]]); T = np.array([[0, 6, 1], [1, 6, 2], [2, 6, 3], [3, 6, 4], [4, 6, 5], [5, 6, 0]])[:, ::-1]
    for i in range(n):
        a = r.uniform(0, 2*math.pi); L = comp*r.uniform(.25, 1)*(1-.5*abs(math.cos(a))*r.random()); p0 = np.array([math.cos(a)*prof/2*r.uniform(.5, 1), math.sin(a)*larg/2*r.uniform(.4, 1), .04]); fx = p0*np.array([1.35, 1.15, 0]); t = np.linspace(0, 1, 7); c = np.stack([p0[0]+(fx[0]-p0[0])*np.minimum(t*4, 1)+.02*np.sin(t*7+i), p0[1]+(fx[1]-p0[1])*np.minimum(t*4, 1)+.02*np.cos(t*6+i), .05+.05*np.sin(np.minimum(t*4, 1)*math.pi)-L*np.clip(t-.12, 0, 1)/.88], 1); H.append(tubo(c, .0016, 3, False))
        for k in range(max(3, int(L/.045))):
            s = r.uniform(.03, 1); p = np.array([np.interp(s, t, c[:, j]) for j in range(3)]); g = folha*r.uniform(.65, 1.15); m = Malha(base*g, np.zeros((7, 3)), base[:, :2], T.copy()); m.graus(r.uniform(25, 80), "y").rot(a+r.uniform(-1.3, 1.3)).mover(*p); F.append(m)
    J = suaviza(junta(F)); C.add(junta(H).mover(x, y, z), "folha_escura", zona, camada); C.add(J.mover(x, y, z), mat, zona, camada)

def moita(C, x, y, z, r0, zona, camada, n=260, mat="folha", folha=.028, seed=0, achat=.75, flores=None, nf=0, rf=.05):
    """Moita arredondada de folhas pequenas (vasos de bancada, arbustos) com flores opcionais em esfera."""
    r = np.random.default_rng(seed); d = r.normal(size=(n, 3)); d[:, 2] = np.abs(d[:, 2])*.9+.02; d /= np.linalg.norm(d, axis=1, keepdims=True); R = r0*(.55+.45*r.random(n)**.5); P = d*R[:, None]*np.array([1, 1, achat*1.35]); f = d*.8+r.normal(size=(n, 3))*.5+np.array([0, 0, .3]); f /= np.linalg.norm(f, axis=1, keepdims=True); u = np.cross(f, r.normal(size=(n, 3))); u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(f, u); s = folha*r.uniform(.7, 1.3, n)[:, None]
    Q = np.stack([P-u*s*.5, P-v*s*.28+f*s*.06, P+u*s*.6, P+v*s*.28+f*s*.06], 1).reshape(-1, 3); nn = np.repeat(d*.7+f*.3, 4, 0); nn /= np.linalg.norm(nn, axis=1, keepdims=True); i = np.arange(n)[:, None]*4; C.add(Malha(Q, nn, np.tile([[0, 0], [.5, 0], [1, 1], [0, .5]], (n, 1)), np.concatenate([i+[0, 1, 2], i+[0, 2, 3]], 0)).mover(x, y, z), mat, zona, camada)
    if flores:
        ms = []
        for k in range(nf): q = r.normal(size=3); q[2] = abs(q[2])*.8+.15; q /= np.linalg.norm(q); b = esfera(rf*r.uniform(.75, 1.15), 9, 6); b.P = b.P*(1+.10*np.sin(b.P[:, :1]*190)*np.cos(b.P[:, 1:2]*170)); ms.append(suaviza(b).mover(*(q*r0*np.array([1, 1, achat*1.35])*1.0)))
        C.add(junta(ms).mover(x, y, z), flores, zona, camada)

def vaso_bacia(C, x, y, z, r0, zona, camada, mat="vaso_cimento", seed=0, h=None):
    """Vaso baixo com planta arbustiva (aparador)."""
    h = h or r0*.75; C.add(torno([(.0001, 0), (r0*.45, 0), (r0*.86, h*.35), (r0, h*.78), (r0*.96, h), (r0*.90, h), (r0*.86, h*.82), (.0001, h*.80)], 32).mover(x, y, z), mat, zona, camada); moita(C, x, y, z+h*.85, r0*1.02, zona, camada, 420, "folha", r0*.20, seed, .72)

def bandeja(C, x, y, z, rot, zona, camada, w=.40, l=.28, mat="nogueira"):
    poe_ms(C, {mat: [placa(ret_arred(w, l, .05), 0, .012, .004), junta([varre_planta(np.concatenate([ret_arred(w-.01, l-.01, .046), ret_arred(w-.01, l-.01, .046)[:1]]), .010, .004, .030, 3, 8, .001)])]}, x, y, z, rot, zona, camada, False)

def espelho_led(C, eixo, c, s, sinal, z0, z1, w, zona, camada, pot=20, mold="cobre"):
    """Espelho grande com moldura de LED frontal (banhos e penteadeira)."""
    q = c+sinal*.024; g = .024; zc = (z0+z1)/2; h = z1-z0; f = lambda a, b, u, v, d0, d1: (min(c+sinal*d0, c+sinal*d1), a, u, max(c+sinal*d0, c+sinal*d1), b, v) if eixo == "x" else (a, min(c+sinal*d0, c+sinal*d1), u, b, max(c+sinal*d0, c+sinal*d1), v)
    a, b = s-w/2, s+w/2; p = [(q, s-sinal*(w/2-g), z0+g), (q, s+sinal*(w/2-g), z0+g), (q, s+sinal*(w/2-g), z1-g), (q, s-sinal*(w/2-g), z1-g)] if eixo == "x" else [(s+sinal*(w/2-g), q, z0+g), (s-sinal*(w/2-g), q, z0+g), (s-sinal*(w/2-g), q, z1-g), (s+sinal*(w/2-g), q, z1-g)]
    C.add(quadri(*p), "espelho", zona, camada, "R"); C.add(cx(*f(a-.012, b+.012, z0-.012, z1+.012, .002, .018)), mold, zona, camada)
    for r in (f(a, a+g, z0, z1, .018, .026), f(b-g, b, z0, z1, .018, .026), f(a+g, b-g, z0, z0+g, .018, .026), f(a+g, b-g, z1-g, z1, .018, .026)): C.add(cx(*r), "led_quente", zona, camada, "E")
    if pot: d = (sinal, 0, 0) if eixo == "x" else (0, sinal, 0); pos = (c+sinal*.10, s, zc) if eixo == "x" else (s, c+sinal*.10, zc); C.luz(tipo="area", pos=pos, tam=(h, w) if eixo == "x" else (w, h), pot=pot, cor="neutra", dire=d)

def frascos(C, itens, zona, camada):
    """Frascos de banho: (x, y, z, raio, altura, material, tampa)."""
    for x, y, z, r, h, mt, tp in itens: C.add(torno([(.0001, 0), (r, 0), (r, h*.76), (r*.86, h*.82), (.0001, h*.82)], 14).mover(x, y, z), mt, zona, camada); C.add(cilindro(r*.62, h*.20, 12).mover(x, y, z+h*.81), tp, zona, camada)

def carro(C, x, y, z, rot, pintura="pintura_azul"):
    """Automovel conceito generico (CC-BY 4.0), sem marca."""
    ps = acervo.pega("carro"); lo, hi = np.full(3, 9e9), np.full(3, -9e9)
    for mt, m in ps:
        m.graus(rot).mover(x, y, z); lo, hi = np.minimum(lo, m.P.min(0)), np.maximum(hi, m.P.max(0)); C.add(m, {"pintura": pintura, "pintura2": "pintura_preta"}.get(mt, mt), "ext", "ext", "G" if mt == "vidro_carro" else "V")
    C.colide(*lo, *hi)
