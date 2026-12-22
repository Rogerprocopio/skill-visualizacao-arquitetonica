"""Gera todas as texturas repetiveis (cor calibrada pela media de materiais.json + normal). Saida: modelo/saida/tex/*.png"""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
AQ = os.path.dirname(os.path.abspath(__file__)); FO = os.path.join(AQ, "acervo", "tex"); SA = os.path.join(AQ, "saida", "tex"); os.makedirs(SA, exist_ok=True)
sys.path.insert(0, AQ); from mats import MAT; cv2.setNumThreads(2)
s2l = lambda x: np.where(x > .04045, ((x+.055)/1.055)**2.4, x/12.92)
l2s = lambda x: np.where(x > .0031308, 1.055*np.power(np.maximum(x, 1e-9), 1/2.4)-.055, x*12.92)
hexl = lambda h: s2l(np.array([int(h[i:i+2], 16)/255 for i in (1, 3, 5)]))

def le(n, R, gira=False, crop=1.0):
    a = cv2.imread(f"{FO}/{n}_d.jpg")[..., ::-1]
    if gira: a = np.rot90(a).copy()
    if crop < 1: k = int(a.shape[0]*crop); a = a[:k, :k]
    return s2l(cv2.resize(a, (R, R), interpolation=cv2.INTER_AREA)/255.)
def len_(n, R, gira=False):
    a = cv2.imread(f"{FO}/{n}_n.jpg")[..., ::-1].astype(np.float32)/127.5-1
    if gira:   # rotaciona imagem e vetores
        a = np.rot90(a).copy(); a = np.stack([-a[..., 1], a[..., 0], a[..., 2]], -1)
    return norm(cv2.resize(a, (R, R), interpolation=cv2.INTER_AREA))
norm = lambda n: n/np.linalg.norm(n, axis=-1, keepdims=True)
lum = lambda a: a @ np.array([.2126, .7152, .0722])
def tinge(a, cor, ctr=1.0, sat=1.0):
    """Leva a media da textura para a cor do material, com contraste e saturacao relativos."""
    m = a.reshape(-1, 3).mean(0); r = a/np.maximum(m, 1e-4); g = lum(r)[..., None]; r = np.maximum(g+(r-g)*sat, .01)**ctr
    r /= r.reshape(-1, 3).mean(0); return r*(hexl(cor) if isinstance(cor, str) else cor)
def grava(n, a): cv2.imwrite(f"{SA}/{n}.png", (np.clip(l2s(a), 0, 1)*255+.5).astype(np.uint8)[..., ::-1])
def gravan(n, a): cv2.imwrite(f"{SA}/{n}.png", (np.clip(norm(a)*.5+.5, 0, 1)*255+.5).astype(np.uint8)[..., ::-1])
def h2n(h, forca):
    """Altura (periodica) -> normal (convencao OpenGL: verde para cima)."""
    dx = (np.roll(h, -1, 1)-np.roll(h, 1, 1))*.5*forca; dy = (np.roll(h, -1, 0)-np.roll(h, 1, 0))*.5*forca
    return norm(np.stack([-dx, dy, np.ones_like(h)], -1))
def soma(n, m): return norm(np.stack([n[..., 0]+m[..., 0], n[..., 1]+m[..., 1], n[..., 2]*m[..., 2]], -1))
def ruido(R, beta, semente, ax=1.0, ay=1.0, fmin=0, fmax=1e9):
    """Ruido espectral periodico, media 0 e desvio 1."""
    g = np.random.default_rng(semente); F = np.fft.fft2(g.standard_normal((R, R))); f = np.fft.fftfreq(R)*R; fx, fy = np.meshgrid(f*ax, f*ay); r = np.hypot(fx, fy); r[0, 0] = 1
    A = r**(-beta/2)*((r >= fmin) & (r <= fmax)); A[0, 0] = 0; h = np.fft.ifft2(F*A).real; return h/h.std()
def dist_grade(R, nx, ny, desl=0):
    """Distancia (px) ate a junta mais proxima e indice da peca. desl: defasagem por fileira (fracao)."""
    y, x = np.mgrid[0:R, 0:R]+.5; h = R/ny; w = R/nx; j = np.floor(y/h).astype(int); xs = x+(j*desl % 1)*w; i = np.floor(xs/w).astype(int) % nx
    dx = np.minimum(xs % w, w-xs % w); dy = np.minimum(y % h, h-y % h); return np.minimum(dx, dy), j*nx+i, (xs % w)/w, (y % h)/h
def liso(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def pecas(idx, sem, amp, n=4096): return (1+np.random.default_rng(sem).normal(0, amp, n))[idx % n]
cor = lambda m: MAT[m]["cor"]
T = {}
def tex(f): T[f.__name__] = f; return f

@tex
def porcelanato():
    R = 2048; d, i, *_ = dist_grade(R, 2, 2); a = .5+.5*np.tanh(ruido(R, 2.6, 1)*.6); v = 1-np.abs(np.tanh(ruido(R, 2.3, 2)*1.4)); b = 1+.13*(a-.5)+.05*np.tanh(ruido(R, 2.0, 6))+.03*v**8+.012*ruido(R, .6, 3, fmin=40)
    c = hexl(cor("porcelanato"))*b[..., None]*pecas(i, 4, .012)[..., None]*np.array([1.0, 1.0, .995]); j = liso(.6, 1.8, d)[..., None]; grava("t_porcelanato", c*j+hexl("#8d8982")*(1-j))
    gravan("n_porcelanato", cv2.resize(h2n(liso(0, 3, d)*1.0+ruido(R, 2.2, 5)*.02, .9), (1024, 1024), interpolation=cv2.INTER_AREA))
@tex
def cinza():
    R = 1024; d, i, *_ = dist_grade(R, 4, 4)
    for n, m, s in (("t_porc_cinza", "porc_externo", 1), ("t_porc_garagem", "porc_garagem", 9)):
        b = 1+.07*np.tanh(ruido(R, 2.4, s))+.045*ruido(R, 1.0, s+1, fmin=16); c = hexl(cor(m))*np.clip(b, .6, 1.5)[..., None]*pecas(i, s+2, .025)[..., None]; j = liso(.5, 1.6, d)[..., None]; grava(n, c*j+hexl("#6e6a63")*(1-j))
    gravan("n_porc_cinza", h2n(liso(0, 2.2, d)+ruido(R, 1.4, 7, fmin=8)*.05, 1.0))
@tex
def laminado():
    a = le("laminate_floor_02", 2048, True); grava("t_laminado", tinge(a, cor("piso_madeira"), .9, .95)); gravan("n_laminado", len_("laminate_floor_02", 1024, True))
@tex
def revest():
    R = 2048; d, i, *_ = dist_grade(R, 2, 4); f = 1+.09*np.tanh(ruido(R, 2.3, 21, 1, 1.8)*.8)+.018*ruido(R, 1.2, 22, 1, 2, fmin=12)+.07*(1-np.abs(np.tanh(ruido(R, 2.4, 23, 1, 1.6)*1.8)))**6
    c = hexl(cor("revest_banho"))*f[..., None]*pecas(i, 24, .012)[..., None]; j = liso(.6, 1.7, d)[..., None]; grava("t_revest", cv2.resize(c*j+hexl("#a08d74")*(1-j), (1024, 1024), interpolation=cv2.INTER_AREA)); gravan("n_revest", cv2.resize(h2n(liso(0, 3, d), 1.0), (1024, 1024), interpolation=cv2.INTER_AREA))
@tex
def kitkat():
    R = 1024; d, i, u, v = dist_grade(R, 40, 6); c = hexl(cor("revest_verde"))*pecas(i, 31, .14)[..., None]*(1+.10*(v-.5)+.05*ruido(R, 1.6, 32))[..., None]; g = np.random.default_rng(33).normal(0, .03, (4096, 3)); c = c*(1+g[i % 4096]); j = liso(.7, 2.0, d)[..., None]
    grava("t_kitkat", c*j+hexl("#b9b4a6")*(1-j)); gravan("n_kitkat", h2n(np.sqrt(np.clip(d/5, 0, 1))*1.6+ruido(R, 2.4, 34)*.25, 1.0))
@tex
def marmore():
    R = 1024; y, x = np.mgrid[0:R, 0:R].astype(np.float32); w1, w2 = ruido(R, 3.2, 41)*60, ruido(R, 3.2, 42)*60
    def amostra(h): return cv2.remap(h.astype(np.float32), (x+w1.astype(np.float32)) % R, (y+w2.astype(np.float32)) % R, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    n1, n2, n3 = amostra(ruido(R, 3.4, 43, 1, 1.5)), amostra(ruido(R, 2.9, 44)), ruido(R, 2.6, 45); v1 = np.exp(-(n1/.035)**2)*liso(-.4, 1.2, n3); v2 = np.exp(-(n2/.02)**2)*.45*liso(-.2, 1.4, -n3)
    v = np.clip(cv2.GaussianBlur(v1, (0, 0), 1.2)*.55+np.exp(-(n1/.22)**2)*.16*liso(-.6, 1, n3)+v2*.5, 0, .75)[..., None]; b = hexl("#e6e2da")*(1+.02*n3)[..., None]; c = b*(1-v)+hexl("#8c857b")*v; grava("t_marmore", tinge(c, cor("marmore"), 1))
@tex
def filete():
    """Filete de pedra: fiadas de altura irregular, pecas de comprimento irregular."""
    R = 1024; g = np.random.default_rng(51); H, idx, alt = np.zeros((R, R)), np.zeros((R, R), int), np.zeros((R, R)); y = 0; k = 0; hs = []
    while y < R:
        h = int(g.choice([20, 26, 34, 42])); h = R-y if R-y-h < 20 else h; hs.append((y, h)); y += h
    for (y, h) in hs:
        x0 = int(g.integers(0, 200)); x = 0
        while x < R:
            w = int(g.integers(90, 330)); w = R-x if R-x-w < 80 else w; ii = (np.arange(x, x+w)+x0) % R; yy, xx = np.mgrid[0:h, 0:w]; d = np.minimum(np.minimum(xx, w-1-xx), np.minimum(yy, h-1-yy)); H[y:y+h, ii] = np.clip(d/4, 0, 1)**.6*g.uniform(.6, 1.0); idx[y:y+h, ii] = k; alt[y:y+h, ii] = d; k += 1; x += w
    n = ruido(R, 1.8, 52, .6, 1.6); b = 1+.16*n+.10*ruido(R, 1.0, 53, fmin=20); tons = np.array([hexl(c) for c in ("#6f6458", "#7d6f5e", "#5d564e", "#857a6b", "#6a5d50", "#78695a")])[g.integers(0, 6, 4096)]
    c = tons[idx % 4096]*np.clip(b, .4, 1.8)[..., None]*pecas(idx, 54, .10)[..., None]*(.25+.75*liso(0, 3.5, alt))[..., None]; grava("t_filete", tinge(c, cor("pedra_ferro"))); gravan("n_filete", h2n(H*5+n*.55, 1.0))
@tex
def granitos():
    R = 1024
    for n, m, s, am in (("t_granito", "soleira", 61, .5), ("t_granito_preto", "granito", 64, .6)):
        a, b = ruido(R, .9, s, fmin=30), ruido(R, 1.2, s+1, fmin=24); c = hexl(cor(m))*(1+am*.45*a+.9*np.clip(b-1.7, 0, 1)*am*2)[..., None]; grava(n, tinge(np.clip(c, .004, 1), cor(m)))
@tex
def travertino():
    R = 1024; f = 1+.07*np.tanh(ruido(R, 2.2, 71, 1, 7))+.035*ruido(R, 1.2, 72, 1, 5, fmin=10); p = ruido(R, 1.2, 73, 1, 2.5, fmin=30); k = liso(2.1, 2.7, p)*.35; grava("t_travertino", tinge(hexl(cor("pedra_clara"))*(f*(1-k))[..., None], cor("pedra_clara")))
@tex
def pastilha():
    R = 1024; d, i, *_ = dist_grade(R, 24, 24); g = np.random.default_rng(81); P = np.array([hexl(c) for c in ("#5f9aa6", "#6eaab2", "#4f8a99", "#7fb6ba", "#5793a5", "#68a3a3")])[g.integers(0, 6, 4096)]
    j = liso(.8, 2.0, d)[..., None]; grava("t_pastilha", tinge(P[i % 4096]*pecas(i, 82, .06)[..., None]*j+hexl("#c9d6d4")*(1-j), cor("pastilha"))); gravan("n_pastilha", h2n(np.clip(d/4, 0, 1)**.5*1.4, 1.0))
@tex
def deck():
    R = 1024; n = 8; w = R//n; src = le("teak_veneer", 2048, True); g = np.random.default_rng(91); c = np.zeros((R, R, 3)); H = np.zeros((R, R)); y = np.arange(R)
    for i in range(n):
        x0, y0 = g.integers(0, 2048-w), g.integers(0, 2048); j = g.integers(0, R); fx = src[(np.arange(R)*1+y0) % 2048][:, x0:x0+w]
        u = np.arange(w)+.5; d = np.minimum(u, w-u); dj = np.abs((y-j+R/2) % R-R/2); borda = liso(1.6, 3.2, d)[None, :]*liso(.8, 2.0, dj)[:, None]; tom = g.uniform(.84, 1.14)
        c[:, i*w:(i+1)*w] = fx*tom*borda[..., None]+hexl("#17110c")*(1-borda[..., None]); H[:, i*w:(i+1)*w] = np.clip(np.minimum(d[None, :], dj[:, None]*2+1.5)/5, 0, 1)**.7*2.2
    grava("t_deck", tinge(c, cor("deck"), .95, .7)); gravan("n_deck", h2n(H+ruido(R, 1.5, 92, 5, .5)*.08, 1.0))
@tex
def madeiras():
    grava("t_carvalho", tinge(le("oak_veneer_01", 1024), cor("carvalho"), .85, .85)); grava("t_teca", tinge(le("teak_veneer", 1024, True), cor("ripado"), 1.0, .62))
    a = le("american_walnut_veneer", 1024, True); g = lum(a); g = (g/g.mean())[..., None]; k = liso(.8, 1.25, g); grava("t_nogueira", tinge(hexl("#3f2c21")*(1-k)+hexl("#7a5b45")*k, cor("nogueira"), 1.15))
@tex
def cimentos():
    a = le("concrete_wall_008", 1024); grava("t_cimento", tinge(lum(a)[..., None]*np.array([1, .98, .95]), cor("concreto"), .8)); a = le("concrete_tiles_02", 1024); grava("t_calcada", tinge(a, cor("calcada"), .75, .6)); gravan("n_calcada", len_("concrete_tiles_02", 1024))
    a = le("clean_asphalt", 1024); grava("t_asfalto", tinge(a, cor("asfalto"), 1.1, .3)); gravan("n_asfalto", len_("clean_asphalt", 1024))
@tex
def solo():
    R = 1024; a = le("leafy_grass", R); g = lum(a); g = g/g.mean(); h = ruido(R, 2.4, 101); k = np.clip(.5+.22*h+.35*(g-1), 0, 1)[..., None]; c = (hexl("#435a24")*(1-k)+hexl("#7d8f45")*k)*(g**.9)[..., None]; grava("t_grama", tinge(c, cor("grama"))); gravan("n_grama", len_("leafy_grass", R))
    grava("t_terra", tinge(le("forest_ground_04", R), cor("terra"), 1, .8)); gravan("n_terra", len_("forest_ground_04", R)); seixo(R)
def seixo(R):
    g = np.random.default_rng(111); n = 520; P = g.random((n, 2))*R; r = g.uniform(.75, 1.3, n); y, x = np.mgrid[0:R, 0:R]; best, sec, ix = np.full((R, R), 9e9), np.full((R, R), 9e9), np.zeros((R, R), int)
    for k, (px, py) in enumerate(P):
        d = np.hypot((x-px+R/2) % R-R/2, (y-py+R/2) % R-R/2)/r[k]; m = d < best; sec = np.where(m, best, np.minimum(sec, d)); best = np.where(m, d, best); ix[m] = k
    e = sec-best; H = np.sqrt(np.clip(e/22, 0, 1)); c = hexl("#c4beb1")*(pecas(ix, 112, .16)*(.18+.82*liso(0, 9, e))*(1+.05*ruido(R, 1.4, 113)))[..., None]; grava("t_seixo", tinge(c, cor("seixo"))); gravan("n_seixo", h2n(H*13, 1.0))
@tex
def tecidos():
    a = le("curly_teddy_natural", 1024, crop=.5); grava("t_boucle", tinge(a, cor("tecido_claro"), 1.1, .5)); gravan("n_boucle", len_("curly_teddy_natural", 1024)); L = lum(le("rough_linen", 1024)); L = L/L.mean(); f = ruido(1024, 1.5, 121)
    for n, m in (("t_linho", "tecido_cinza"), ("t_linho_esc", "tecido_grafite"), ("t_linho_terra", "tecido_terra"), ("t_linho_verde", "tecido_verde")): grava(n, tinge((L*(1+.03*f))[..., None]*np.ones(3), cor(m), 1.6))
    gravan("n_linho", len_("rough_linen", 1024)); R = 1024; y, x = np.mgrid[0:R, 0:R]; b = 1+.10*np.sin(y*2*np.pi*32/R)+.05*ruido(R, 1.0, 122, 1, 1)+.05*np.tanh(ruido(R, 2.4, 123, 1, 4)); grava("t_tapete", tinge(hexl(cor("tapete"))*b[..., None], cor("tapete")))
    gravan("n_couro", len_("leather_white", 512)); gravan("n_reboco", len_("plastered_wall_04", 1024))
@tex
def diversos():
    a = le("brick_wall_04", 1024); g = lum(a); g /= g.mean(); d, i, *_ = dist_grade(1024, 4, 14, .5); j = liso(3, 7, d+ruido(1024, 1.6, 131)*1.2)[..., None]; c = hexl("#a4664a")*(pecas(i, 132, .12)*(1+.12*ruido(1024, 1.5, 133)))[..., None]*j+hexl("#b9a893")*(1-j); grava("t_tijolo", tinge(c, cor("tijolo"))); gravan("n_tijolo", h2n(np.clip(d/7, 0, 1)*4+ruido(1024, 1.6, 134)*.4, 1.0))
    grava("t_tronco", tinge(le("palm_tree_bark", 1024)[380:892, 480:992], cor("tronco"), .8, .7)); y = np.arange(1024); h = np.abs(((y*24/1024) % 1)-.5); gravan("n_ranhura", soma(h2n(np.repeat((liso(.0, .12, h)*4)[:, None], 1024, 1), 1.0), h2n(ruido(1024, 1.4, 135, fmin=10)*.3, 1.0)))
@tex
def quadros():
    W, H, k = 768, 1024, 4
    def tela(fundo, formas, n, s):
        a = np.full((H*k//2, W*k//2, 3), 0, np.uint8); a[:] = [int(fundo[i:i+2], 16) for i in (1, 3, 5)]; q = k/2
        for f in formas:
            c = tuple(int(f[1][i:i+2], 16) for i in (1, 3, 5))
            if f[0] == "c": cv2.circle(a, (int(f[2]*W*q), int(f[3]*H*q)), int(f[4]*W*q), c, -1 if len(f) < 6 else int(f[5]*W*q), cv2.LINE_AA)
            elif f[0] == "p": cv2.fillPoly(a, [np.array([(x*W*q, y*H*q) for x, y in f[2]], np.int32)], c, cv2.LINE_AA)
            elif f[0] == "e": cv2.ellipse(a, (int(f[2]*W*q), int(f[3]*H*q)), (int(f[4]*W*q), int(f[5]*H*q)), f[6], 0, 360, c, -1, cv2.LINE_AA)
        a = cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA); a = s2l(a/255.); r = cv2.resize(ruido(1024, 1.3, s, fmin=6), (W, H)); r2 = cv2.resize(ruido(1024, 2.6, s+1), (W, H)); a = a*(1+.05*r+.05*np.tanh(r2))[..., None]; b = np.ones((H, W, 1)); m = 34; b[:m] = b[-m:] = 0; b[:, :m] = b[:, -m:] = 0
        grava(n, cv2.resize(a*b+hexl("#efeae0")*(1-b), (512, 512), interpolation=cv2.INTER_AREA))
    tela("#e2d5c0", [("c", "#b5613c", .62, .30, .20), ("e", "#6b7a63", .28, .72, .42, .24, -18), ("e", "#3a3a38", .75, .86, .40, .15, 12), ("e", "#c9a982", .16, .45, .16, .22, 24), ("c", "#3a3a38", .62, .30, .245, .006)], "t_quadro_a", 141)
    onda = lambda y0, a, f: [(x, y0+a*np.sin(x*f+y0*9)) for x in np.linspace(0, 1, 40)]+[(1, 1.1), (0, 1.1)]
    tela("#d9d3c4", [("c", "#d08a52", .68, .26, .12), ("p", "#a9b0a0", onda(.46, .05, 6)), ("p", "#7d8a7b", onda(.58, .06, 5)), ("p", "#566356", onda(.70, .05, 7)), ("p", "#33403a", onda(.84, .04, 6))], "t_quadro_b", 144)
@tex
def folhagem():
    """Ramo com folhas (recorte alfa) para copas, arbustos e cercas vivas."""
    S = 2048; g = np.random.default_rng(151); a = np.zeros((S, S, 3), np.float32); al = np.zeros((S, S), np.float32); a[:] = np.array([.22, .33, .12])
    def folha(cx_, cy, ang, L, w, tom):
        t = np.linspace(0, 1, 14); r = w*np.sin(np.pi*t**.8)*.5; ca, sa = np.cos(ang), np.sin(ang); curva = .12*L*np.sin(np.pi*t)*g.choice([-1, 1]); X = t*L; pts = np.concatenate([np.stack([X, r+curva], 1), np.stack([X, -r+curva], 1)[::-1]]); q = np.stack([cx_+pts[:, 0]*ca-pts[:, 1]*sa, cy+pts[:, 0]*sa+pts[:, 1]*ca], 1).astype(np.int32)
        cv2.fillPoly(al, [q], 1., cv2.LINE_AA); cv2.fillPoly(a, [q], tuple(float(v) for v in tom), cv2.LINE_AA); m = np.stack([cx_+X*ca-curva*sa, cy+X*sa+curva*ca], 1).astype(np.int32); cv2.polylines(a, [m], False, tuple(float(v*1.35) for v in tom), 3, cv2.LINE_AA)
    ramos = [((S*.5, S*.97), -np.pi/2, S*.86)]+[((S*.5, S*(.93-.13*i)), -np.pi/2+s*(.95-.05*i), S*(.47-.045*i)) for i in range(6) for s in (-1, 1)]
    for (x, y), an, L in ramos: cv2.line(al, (int(x), int(y)), (int(x+L*np.cos(an)*.95), int(y+L*np.sin(an)*.95)), 1., 7, cv2.LINE_AA); cv2.line(a, (int(x), int(y)), (int(x+L*np.cos(an)), int(y+L*np.sin(an))), (.20, .15, .09), 7, cv2.LINE_AA)
    F = []
    for (x, y), an, L in ramos[1:]+ramos[:1]:
        for t in np.linspace(.18, 1, 11):
            for s in (-1, 1): F.append((x+L*t*np.cos(an), y+L*t*np.sin(an), an+s*g.uniform(.5, 1.0)*(1.15-t*.9)))
    g.shuffle(F)
    for x, y, an in F:
        k = g.uniform(.65, 1.45); q = g.uniform(-1, 1); folha(x, y, an, g.uniform(150, 215), g.uniform(62, 88), np.array([.105+.03*q, .185+.01*q, .045])*k)
    a = cv2.resize(a, (512, 512), interpolation=cv2.INTER_AREA); al = cv2.resize(al, (512, 512), interpolation=cv2.INTER_AREA); m = al > .5; me = a[m].mean(0); a = np.where(al[..., None] > .02, a, me); a = a*hexl(cor("folhagem"))/me
    cv2.imwrite(f"{SA}/t_folhagem.png", np.dstack([(np.clip(l2s(a), 0, 1)*255+.5).astype(np.uint8)[..., ::-1], (np.clip(al, 0, 1)*255).astype(np.uint8)]))

def veios(R, s, larg, freq=5, warp=26, ax=1, ay=1):
    """Rede de veios de espessura controlada (px): distancia a curva zero de um ruido suave deformado por turbulencia."""
    y, x = np.mgrid[0:R, 0:R].astype(np.float32); w1, w2 = (ruido(R, 2.9, s+k, fmax=70)*warp for k in (0, 1)); n = ruido(R, 1.5, s+2, ax, ay, fmax=freq)
    n = cv2.remap(n.astype(np.float32), (x+w1.astype(np.float32)) % R, (y+w2.astype(np.float32)) % R, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP); gx = (np.roll(n, -2, 1)-np.roll(n, 2, 1))/4; gy = (np.roll(n, -2, 0)-np.roll(n, 2, 0))/4
    d = np.abs(n)/np.maximum(cv2.GaussianBlur(np.hypot(gx, gy), (0, 0), 3), 2e-3); return np.exp(-(d/larg)**2)
@tex
def marmores_escuros():
    R = 1024; m, m2, m3 = (ruido(R, 2.8, k, fmax=12) for k in (201, 202, 203)); jun = lambda *v: 1-np.prod([1-np.clip(q, 0, 1) for q in v], 0)
    # nero marquina: preto com veios brancos esparsos
    v = jun(veios(R, 210, 2.0, 4)*liso(.1, 1.3, m)*.62, veios(R, 214, 1.2, 7, 20)*liso(.2, 1.4, m2)*.46, veios(R, 218, 1.0, 10, 16)*liso(.4, 1.5, m3)*.36, veios(R, 210, 9, 4)*liso(.3, 1.5, m)*.03)[..., None]
    b = hexl("#161618")*(1+.16*np.tanh(ruido(R, 2.2, 205)))[..., None]; grava("t_marmore_preto", b*(1-v)+hexl("#d6c6ae")*v)
    # granito escovado preto com ondas cinza
    o = ruido(R, 2.7, 221, 1, 3.5, fmax=60); y, x = np.mgrid[0:R, 0:R].astype(np.float32); w = ruido(R, 3.3, 222)*70; o = cv2.remap(o.astype(np.float32), (x+w.astype(np.float32)) % R, (y+np.roll(w, 300, 1).astype(np.float32)) % R, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP); f = ruido(R, 1.0, 224, fmin=24)
    k = jun(liso(.7, 2.4, o)*.34, veios(R, 226, 3.0, 6, 34, 1, 3)*liso(-.2, 1.2, m)*.42, veios(R, 230, 1.5, 10, 30, 1, 3)*liso(-.1, 1.2, m2)*.4)*np.clip(1+.30*f, .3, 1.7); grava("t_granito_veio", hexl("#151416")*(1+.12*f)[..., None]*(1-k[..., None])+hexl("#8c8680")*k[..., None])
    # marrom escuro com veios ferrugem e creme
    v1 = jun(veios(R, 231, 2.2, 5, 40)*liso(-.4, 1.0, m), veios(R, 235, 1.8, 9, 24)*liso(-.2, 1.2, m2)*.8)[..., None]; v2 = (veios(R, 241, 1.6, 6, 30)*liso(0, 1.2, -m))[..., None]; b = hexl("#1f1814")*(1+.45*np.tanh(ruido(R, 2.5, 245)))[..., None]; c = b*(1-v1*.75)+hexl("#8d5c3e")*v1*.75; grava("t_marmore_marrom", c*(1-v2*.42)+hexl("#cbb8a0")*v2*.42)
@tex
def canelado():
    R = 512; y, x = np.mgrid[0:R, 0:R]+.5; p = (y*20/R) % 1; h = np.sqrt(np.clip(1-((p-.5)/.46)**2, 0, 1)); so = .42+.58*liso(.0, .55, h); d = 1+.03*ruido(R, 1.8, 251, 1, 3); grava("t_canelado", tinge(hexl(cor("canelado"))*(so*d)[..., None], cor("canelado"))); gravan("n_canelado", h2n(h*7, 1.0))
@tex
def paralelo():
    """Paralelepipedo rosado em fiadas irregulares."""
    R = 1024; g = np.random.default_rng(261); n = 15; H = np.zeros((R, R)); D = np.zeros((R, R)); I = np.zeros((R, R), int); k = 0; ys = np.round(np.linspace(0, R, n+1)).astype(int); wob = ruido(R, 2.6, 262)*3.0
    for a, b in zip(ys[:-1], ys[1:]):
        x0 = int(g.integers(0, 70)); x = 0
        while x < R:
            w = int(g.integers(54, 84)); w = R-x if R-x-w < 50 else w; ii = (np.arange(x, x+w)+x0) % R; yy, xx = np.mgrid[0:b-a, 0:w]; d = np.minimum(np.minimum(xx+.5, w-.5-xx), np.minimum(yy+.5, b-a-.5-yy)); q = np.hypot(np.maximum(0, abs(xx-w/2)-w/2+12), np.maximum(0, abs(yy-(b-a)/2)-(b-a)/2+12)); D[a:b, ii] = np.minimum(d, 12-q); I[a:b, ii] = k; k += 1; x += w
    D = np.clip(D+wob, 0, 40); tons = np.array([hexl(c) for c in ("#b89a87", "#a88a78", "#c4ab98", "#9d8374", "#b58f78", "#c9b8a6", "#8f7a6e", "#bfa08c")])[g.integers(0, 8, 4096)]; f = ruido(R, 1.3, 263, fmin=10); j = liso(3.0, 7.0, D)[..., None]
    c = tons[I % 4096]*pecas(I, 264, .08)[..., None]*np.clip(1+.12*f, .5, 1.5)[..., None]*j+hexl("#6d6258")*(1-j); grava("t_paralelo", tinge(c, cor("paralelo"))); gravan("n_paralelo", h2n(np.clip(D/13, 0, 1)**.5*7+f*.5, 1.0))
@tex
def pedra_mos():
    """Atlas 4x4 de pedras em tons de ferrugem, marrom e cinza (cada bloco do mosaico usa um pedaco de um quadrante)."""
    R = 1024; g = np.random.default_rng(271); q = R//4; T_ = ["#8a5a3a", "#6f5a4a", "#9c6b45", "#5d544d", "#7d5138", "#8f7259", "#6a5f57", "#a57a55", "#74503b", "#837064", "#94603c", "#5a4a40", "#a1846a", "#7b5e4a", "#66584d", "#8f6547"]
    y, x = np.mgrid[0:R, 0:R]; i = (y//q)*4+x//q; tons = np.array([hexl(c) for c in T_]); a, b, m = ruido(R, 2.0, 272), ruido(R, 1.1, 273, fmin=16), ruido(R, 2.6, 274, 1, 2.5); quente = np.array([1.25, .95, .72]); c = tons[i]*np.clip(1+.24*a+.14*b, .35, 1.8)[..., None]; k = liso(.4, 1.8, m)[..., None]*.6; c = c*(1-k)+c*quente*k
    grava("t_pedra_mos", tinge(c, cor("pedra_mos"))); gravan("n_pedra_mos", h2n(a*3.2+b*.7, 1.0))
@tex
def palhinha():
    """Palhinha indiana 4x4 celulas, com recorte alfa."""
    S = 1024; n = 4; c = S/n; y, x = np.mgrid[0:S, 0:S]+.5; al = np.zeros((S, S)); lz = np.zeros((S, S)); e = c*.055
    def fio(d, per, off, w, z):
        nonlocal al, lz
        t = np.abs((d+off+per/2) % per-per/2); m = t < w; al = np.where(m, 1, al); lz = np.where(m, z*(1-.45*(t/w)**2), lz)
    for o in (-c*.16, c*.16): fio(y, c, o, e, .82)
    for o in (-c*.16, c*.16): fio(x, c, o, e, .95)
    r = c/np.sqrt(2); fio((x+y)/np.sqrt(2), r, r*.5, e*1.25, 1.08); fio((x-y)/np.sqrt(2), r, r*.5, e*1.25, 1.18)
    c_ = hexl(cor("palhinha"))*np.maximum(lz, .35)[..., None]; m = al > .5; c_ = c_*hexl(cor("palhinha"))/c_[m].mean(0); a = cv2.resize(c_, (512, 512), interpolation=cv2.INTER_AREA); al = cv2.resize(al, (512, 512), interpolation=cv2.INTER_AREA)
    cv2.imwrite(f"{SA}/t_palhinha.png", np.dstack([(np.clip(l2s(a), 0, 1)*255+.5).astype(np.uint8)[..., ::-1], (np.clip(al, 0, 1)*255).astype(np.uint8)]))
@tex
def tapetes_couro():
    R = 1024; y, x = np.mgrid[0:R, 0:R]; n = ruido(R, 1.2, 281, 3, 1, fmin=8); p = (y*20/R+.35*np.tanh(ruido(R, 2.6, 282, .3, 1))) % 1; k = liso(.12, .30, np.abs(p-.5))[..., None]; c = (hexl("#c9b9a8")*(1-k)+hexl("#8b6f62")*k)*np.clip(1+.16*n+.10*np.sin(x*2*np.pi*90/R), .4, 1.7)[..., None]; grava("t_tapete_listrado", tinge(c, cor("tapete_listrado")))
    t = 1+.30*np.sin(x*2*np.pi*48/R)*np.sin(y*2*np.pi*48/R)+.16*ruido(R, .9, 283, 1, 3, fmin=8)+.05*np.tanh(ruido(R, 2.4, 284)); grava("t_tapete_cinza", tinge(hexl(cor("tapete_cinza"))*np.clip(t, .3, 2)[..., None], cor("tapete_cinza")))
    m = 1+.16*np.tanh(ruido(R, 2.3, 285)*.9)+.03*ruido(R, 1.0, 286, fmin=30); grava("t_couro", tinge(hexl(cor("couro_caramelo"))*m[..., None]*(1+.05*np.tanh(ruido(R, 2.6, 287)))[..., None]**np.array([.6, 1.2, 1.8]), cor("couro_caramelo")))

@tex
def telha():
    """telha ceramica colonial: 8 canais x 5 fiadas em 2,0 x 2,0 m; v sobe a agua do telhado"""
    R = 2048; y, x = np.mgrid[0:R, 0:R]+.5; nx, ny = 8, 5; w, h = R/nx, R/ny; v = (R-y)/h; f = np.floor(v).astype(int) % ny; c = np.floor(x/w).astype(int) % nx; u = (x % w)/w; t = v % 1
    capa = np.sqrt(np.clip(1-((u-.5)/.31)**2, 0, 1)); canal = -.55*np.sqrt(np.clip(1-((np.where(u < .5, u, u-1))/.24)**2, 0, 1)); a = np.maximum(capa, canal)-.16*t; borda = liso(0, .05, t)*.12; alt = a+borda
    k = (1+np.random.default_rng(311).normal(0, .11, 4096))[(f*nx+c)*2+(capa > canal)]; mancha = 1+.16*np.tanh(ruido(R, 2.2, 312))+.05*ruido(R, 1.0, 313, fmin=20); somb = (.30+.70*liso(-.75, .95, a)**.8)*(.45+.55*liso(.0, .12, t)); musgo = np.clip(ruido(R, 2.0, 314)-1.2, 0, 1)[..., None]*.35
    q = hexl(cor("telha_ceramica"))*(k*mancha*somb)[..., None]; q = q*(1-musgo)+hexl("#4a4334")*musgo; grava("t_telha_cer", cv2.resize(tinge(q, cor("telha_ceramica")), (1024, 1024), interpolation=cv2.INTER_AREA)); g = cv2.GaussianBlur(np.pad(alt.astype(np.float32), 16, mode="wrap"), (0, 0), 3)[16:-16, 16:-16]; gravan("n_telha_cer", cv2.resize(h2n(g, R/nx*.42), (1024, 1024), interpolation=cv2.INTER_AREA))
@tex
def predio():
    """fachada generica de edificio vizinho: 4 vaos x 4 pavimentos em 12 x 12 m"""
    R = 1024; y, x = np.mgrid[0:R, 0:R]+.5; n = 4; u, v = (x*n/R) % 1, ((R-y)*n/R) % 1; i = (np.floor((R-y)*n/R)*n+np.floor(x*n/R)).astype(int); g = np.random.default_rng(321)
    for nm, (a, b, c, d) in {"predio": (.14, .86, .30, .82), "predio_b": (.06, .94, .20, .88)}.items():
        jan = ((u > a) & (u < b) & (v > c) & (v < d)); mont = np.abs(u-.5) < .012; laje = (v < .05); viva = (g.random(16) < .22)[i]; vid = np.where(viva[..., None], hexl("#c9a878")*.9, hexl("#2c353b")*(1+.35*g.normal(0, 1, 16))[i][..., None].clip(.4, 1.8)); p = hexl(cor(nm))*(1+.05*np.tanh(ruido(R, 2.0, 322)))[..., None]*np.where(laje, .78, 1)[..., None]
        grava("t_"+nm, np.where((jan & ~mont)[..., None], vid, p))

if __name__ == "__main__":
    import inspect
    CO = os.path.join(SA, "..", "tex_cores.json"); velho = json.load(open(CO)) if os.path.exists(CO) else {}; agora = {k: v["cor"] for k, v in MAT.items() if "cor" in v}; q = [x for x in sys.argv[1:] if x in T] or list(T)
    if "--atualiza" in sys.argv:            # so as texturas cuja cor de material mudou (ou que ainda nao existem)
        mud = {k for k, c in agora.items() if velho.get(k) != c}; falta = {v for m in MAT.values() for k, v in m.items() if k in ("tex", "nor") and not os.path.exists(f"{SA}/{v}.png")}; fonte = {k: inspect.getsource(f) for k, f in T.items()}
        q = [k for k, s in fonte.items() if any(f'"{m}"' in s for m in mud) or any(f'"{t}"' in s for t in falta)] if velho else list(T)
        if any(not any(f'"{m}"' in s for s in fonte.values()) and "tex" in MAT[m] and "mul" not in MAT[m] and "t_"+m == MAT[m]["tex"] for m in mud): q = list(T)
        if not q: json.dump(agora, open(CO, "w")); print("texturas em dia"); sys.exit()
    with ThreadPoolExecutor(3) as ex: list(ex.map(lambda k: T[k](), q))
    json.dump(agora, open(CO, "w")); print(len(q), "geradas;", len(os.listdir(SA)), "texturas no total"); falta = {v for m in MAT.values() for k, v in m.items() if k in ("tex", "nor")}-{f[:-4] for f in os.listdir(SA)}; print("faltando:", falta)
