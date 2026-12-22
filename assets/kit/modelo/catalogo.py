"""Catalogo de moveis e objetos. Cada peca e montada em coordenadas locais: costas em y = 0 (parede), frente para +y, centrada em x = 0, piso em z = 0.
Assinatura: f(C, L, P, H, **opcoes), com L = largura (x), P = profundidade (y), H = altura. Medidas padrao e etiquetas em CAT."""
import math
import numpy as np
from shapely.geometry import box
from geo import caixa, cilindro, cx, disco, esfera, junta, quadri, reta, torno, tubo
from pecas import *
from pecas import _sup      # noqa

CAT = {}
def peca(L, P, H, costas=True, alto=None, **k):
    """registra a peca. costas: encosta na parede; alto: altura do obstaculo (para nao tapar janelas)"""
    def d(f): CAT[f.__name__] = dict(f=f, L=L, P=P, H=H, costas=costas, alto=H if alto is None else alto, doc=(f.__doc__ or "").strip(), op=k); return f
    return d
Zn = (None, None)           # zona e camada sao preenchidas na insercao

def tampo(C, L, P, z, e, mat, r=.03, cy=None): C.add(placa(ret_arred(L, P, r), z-e, z, .006).mover(0, P/2 if cy is None else cy, 0), mat, *Zn)

# =============================================================================== estar
@peca(2.4, .95, .75)
def sofa(C, L, P, H, mat="couro_bege", chaise=0, lado="esq", **k):
    """sofa; chaise > 0 (profundidade total, ex. 1.6) no lado esq/dir de quem olha para ele. mat: couro_bege, tecido_greige, tecido_claro..."""
    from geo import Cena
    T = Cena(); a = 0 if chaise else .17; ch = .95 if chaise else 0; n = max(1, round((L-.17-a-ch)/.85)); sofa_couro(T, -P, 0, a, L-.17, 0, None, None, ch, chaise or P, mat, n)
    if chaise and lado == "dir":
        for m, *_ in T.livres: m.escala(1, -1, 1).mover(0, L, 0)
        T.colisores = [(a, L-e, c_, d, L-b, f) for a, b, c_, d, e, f in T.colisores]
    C.insere(T, -L/2, 0, 0, -90)                      # o original olha para -x

@peca(.78, .80, .74, costas=False)
def poltrona(C, L, P, H, modelo="redonda", mat=None, **k):
    """modelo: redonda (boucle) | madeira (estrutura de freijo)"""
    if modelo == "madeira": poltrona_madeira(C, 0, P/2, 0, 0, *Zn, alm=k.get("almofada", True))
    else: poltrona_redonda(C, 0, P/2, 0, 0, *Zn, mat or "tecido_claro")

@peca(1.1, .6, .36, costas=False)
def mesa_centro(C, L, P, H, mat="freijo", redonda=False, **k):
    """mesa de centro com livros e vaso"""
    ct = superelipse(L/2, (L if redonda else P)/2, 2 if redonda else 3.2, 56); y = (L if redonda else P)/2; C.add(placa(ct, H-.035, H, .012).mover(0, y, 0), mat, *Zn); C.add(junta([placa(ct*.62, .0, .02, .006), cilindro(.05, H-.035, 20)]).mover(0, y, 0), "metal_preto", *Zn)
    livro(C, -.18*L, y, H, 12, *Zn, .22, .30, .03, capa="laca_fendi"); livro(C, -.18*L, y, H+.03, 4, *Zn, .19, .26, .026, capa="papel"); vaso_bacia(C, .20*L, y+.02, H, .085, *Zn, "ceramica_crua", 3); C.colide(-L/2, y-P/2, 0, L/2, y+P/2, H)

@peca(.45, .45, .55, costas=False)
def mesa_lateral(C, L, P, H, mat="nogueira", luz=True, **k):
    """mesinha redonda; luz: abajur"""
    C.add(junta([placa(superelipse(L/2, L/2, 2, 36), H-.025, H, .008), torno([(.0001, 0), (L*.30, 0), (L*.26, .03), (.03, .08), (.03, H-.025), (.0001, H-.025)], 24)]).mover(0, P/2, 0), mat, *Zn); C.colide(-L/2, 0, 0, L/2, P, H)
    if luz: abajur(C, 0, P/2, H, *Zn)
    else: caneca(C, .06, P/2, H, *Zn); livro(C, -.05, P/2, H, 20, *Zn, .15, .21)

@peca(2.2, 1.6, .012, costas=False, alto=0)
def tapete(C, L, P, H, mat="tapete_listrado", **k):
    """mat: tapete_listrado, tapete_cinza, tapete, tapete_ext"""
    C.add(cx(-L/2, 0, 0, L/2, P, .012, .004, 1, .2), mat, *Zn)

@peca(2.4, .42, 2.3)
def painel_tv(C, L, P, H, mat="freijo", centro="painel_creme", movel="laca_off", polegadas=65, estilo="ripado", objetos=True, **k):
    """parede da TV: painel ripado com faixa central, rack suspenso, TV e fita de luz. estilo: ripado | liso"""
    w = polegadas*.0254*.872; m = min(L*.62, w+.5)
    if estilo == "ripado": ripado(C, "y", 0, 1, -L/2, -m/2, 0, H, mat, *Zn); ripado(C, "y", 0, 1, m/2, L/2, 0, H, mat, *Zn); C.cubo(-m/2, 0, 0, m/2, .05, H, centro, *Zn, sem="tbc")
    else: C.cubo(-L/2, 0, 0, L/2, .04, H, mat, *Zn, sem="tb")
    r = min(L*.9, max(m, 1.6)); q = .27; armario(C, -r/2, .05, q, r/2, P, q+.40, "y+", max(2, round(r/.6)), movel, *Zn, puxador="none", rodape=0, sem="t"); fita(C, -r/2+.04, .09, q-.010, r/2-.04, .10, q-.002, (0, .15, q-.015), (r*.9, .05), 6, *Zn); tv(C, "y", .05, 0, 1, 1.32, w, *Zn, .02)
    if objetos: vaso_perfil(C, -r/2+.20, .24, q+.40, ANFORA, "ceramica_crua", *Zn, 26, .9); livro(C, r/2-.26, .24, q+.40, 80, *Zn, .19, .27); livro(C, r/2-.26, .24, q+.428, 95, *Zn, .16, .24, .024, capa="papel")

@peca(1.6, .36, 2.2)
def estante(C, L, P, H, mat="carvalho", vaos=3, luz=True, **k):
    """estante aberta com livros, vasos e luz em cada prateleira"""
    e = .025; r = np.random.default_rng(int(L*100)); n = vaos; W = (L-e)/n; C.plano_fundo = None; C.ver("y", .006, 1, box(-L/2, 0, L/2, H), mat, *Zn, atlas="A4", dens=.8); hs = np.linspace(.08, H-e, max(4, int(H/.40)))
    for i in range(n+1): a = -L/2+i*W; C.cubo(a, 0, 0, a+e, P, H, mat, *Zn, sem="tb", dens=.9)
    for j, h in enumerate(hs):
        for i in range(n):
            a = -L/2+i*W+e; b = a+W-e; C.cubo(a, 0, h, b, P, h+e, mat, *Zn, sem="tlr", dens=.9)
            if j == len(hs)-1: continue
            if luz and j == len(hs)-2: fita(C, a+.02, P*.3, hs[j+1]-.008, b-.02, P*.3+.01, hs[j+1]-.001, ((a+b)/2, P*.35, hs[j+1]-.012), (W*.8, .03), 2.2, *Zn)
            q = r.integers(5); m = (a+b)/2; z = h+e
            if q == 0: livros(C, a+.05, P*.45, z, int(6+W*8), *Zn, "x", int(r.integers(99)))
            elif q == 1: vaso_perfil(C, m, P*.5, z, [AMBAR, ANFORA, GARRAFAO, CILINDRO][r.integers(4)], ["ceramica_crua", "ceramica", "vaso_preto"][r.integers(3)], *Zn, 22, .62)
            elif q == 2: vaso_bacia(C, m, P*.5, z, .075, *Zn, "ceramica_crua", int(r.integers(99)))
            elif q == 3: [livro(C, m, P*.5, z+t*.028, r.uniform(-8, 8), *Zn, .17, .24, .026, capa=["laca_fendi", "couro_caramelo", "papel"][t]) for t in range(3)]
    C.colide(-L/2, 0, 0, L/2, P, H)

@peca(1.6, .40, .85)
def aparador(C, L, P, H, mat="nogueira", porta="ripado", espelho_redondo=False, quadro_=None, **k):
    """buffet/aparador com portas ripadas ou lisas e objetos"""
    armario(C, -L/2, 0, .12, L/2, P, H-.03, "y+", max(2, round(L/.55)), mat, *Zn, puxador="none", rodape=0, sem="t"); C.cubo(-L/2-.01, 0, H-.03, L/2+.01, P+.01, H, mat, *Zn, sem="t", rot=True)
    if porta == "ripado": ripado(C, "y", P, 1, -L/2+.02, L/2-.02, .13, H-.04, mat, *Zn, .042, .027, .016)
    for sx in (-1, 1): C.add(junta([caixa(.03, .03, .12).mover(sx*(L/2-.08), y, 0) for y in (.06, P-.06)]), "metal_preto", *Zn)
    vaso_perfil(C, -L*.32, P*.5, H, AMBAR, "ceramica_ambar", *Zn, 28, 1.15); vaso_perfil(C, -L*.32+.17, P*.55, H, AMBAR, "ceramica_ambar", *Zn, 28, .85); vaso_bacia(C, L*.30, P*.5, H, .12, *Zn, seed=2); livro(C, .02, P*.5, H, 86, *Zn, .19, .27, .03, capa="papel")
    if quadro_: quadro(C, "y", 0, 0, 1, 1.62, min(1.2, L*.7), .8, quadro_, *Zn)

@peca(.8, .03, 1.1, alto=0)
def quadro_parede(C, L, P, H, z=1.55, mat="quadro_a", mold="metal_preto", **k):
    """quadro com o centro na altura z. mat: quadro_a | quadro_b"""
    quadro(C, "y", 0, 0, 1, z, L, H, mat, *Zn, mold)

@peca(1.0, .05, 1.8, alto=0)
def espelho_parede(C, L, P, H, z=1.3, led=0, **k): espelho_led(C, "y", 0, 0, 1, z-H/2, z+H/2, L, *Zn, led, "metal_preto")

@peca(2.4, .06, 2.4, alto=0)
def painel_ripado(C, L, P, H, mat="freijo", z=0, passo=.062, **k): ripado(C, "y", 0, 1, -L/2, L/2, z, z+H, mat, *Zn, passo, passo*.64, .028); C.colide(-L/2, 0, z, L/2, .04, z+H)

@peca(1.4, .35, 2.4)
def lareira(C, L, P, H, mat="marmore_marrom", **k):
    """lareira ecologica embutida em volume de pedra"""
    a, b, z0, z1 = -L*.32, L*.32, .42, .86
    C.cubo(-L/2, 0, 0, L/2, P, z0, mat, *Zn, sem="tbc"); C.cubo(-L/2, 0, z1, L/2, P, H, mat, *Zn, sem="tc"); C.cubo(-L/2, 0, z0, a, P, z1, mat, *Zn, sem="tbc", mats={"r": "vaso_preto"}); C.cubo(b, 0, z0, L/2, P, z1, mat, *Zn, sem="tbc", mats={"l": "vaso_preto"}); C.hor(box(a, 0, b, P), z0, True, "vaso_preto", *Zn, atlas="A4"); C.ver("y", .02, 1, box(a, z0, b, z1), "vaso_preto", *Zn, atlas="A4")
    r = np.random.default_rng(3); C.add(junta([esfera(r.uniform(.02, .045), 7, 5).mover(r.uniform(a+.08, b-.08), P*.5+r.uniform(-.04, .04), z0+.03) for _ in range(40)]), "bronze_brasa", *Zn, "E"); C.luz(tipo="area", pos=(0, P*.6, z0+.12), tam=(b-a-.1, .10), pot=10, cor="brasa", dire=(0, .6, .5)); C.colide(-L/2, 0, 0, L/2, P, H)

# =============================================================================== jantar
@peca(2.0, 1.0, .76, costas=False)
def mesa_jantar(C, L, P, H, lugares=6, forma="oval", mat="concreto_mesa", cadeira="couro", mat_cadeira=None, cabeceira=None, centro=True, base=None, **k):
    """mesa com cadeiras em volta (a medida L x P e so do tampo; reserve ~.75 m em volta). forma: oval | retangular | redonda. cadeira: couro | concha | palhinha"""
    y = P/2; a, b = L/2, P/2
    if forma == "redonda": b = a; y = a
    ct = superelipse(a, b, {"oval": 2.55, "retangular": 9, "redonda": 2}[forma], 72) if forma != "retangular" else ret_arred(L, P, .03)
    C.add(placa(ct, H-.045, H, .016 if forma != "retangular" else .006).mover(0, y, 0), mat, *Zn)
    if forma == "retangular" and base != "central": C.add(junta([caixa(.06, .06, H-.045, .004, 1, .3).mover(sx*(a-.10), y+sy*(b-.10), 0) for sx in (-1, 1) for sy in (-1, 1)]+[caixa(L-.26, .03, .05, .003, 1).mover(0, y+sy*(b-.10), H-.10) for sy in (-1, 1)]), k.get("mat_base", mat if mat not in ("concreto_mesa",) else "metal_preto"), *Zn)
    else: C.add(placa(superelipse(a*.40, b*.47, 2.3, 48), 0, H-.044, .012, (.0001, .5, .85)).mover(0, y, 0), k.get("mat_base", mat), *Zn)
    f = {"couro": lambda *q: cadeira_couro(C, *q, *Zn, mat_cadeira or "couro_caramelo"), "concha": lambda *q: cadeira_concha(C, *q, *Zn, mat_cadeira or "tecido_greige"), "palhinha": lambda *q: cadeira_palhinha(C, *q, *Zn)}[cadeira]; r = np.random.default_rng(5)
    if forma == "redonda":
        for i in range(lugares): t = 2*math.pi*(i+.5)/lugares; f(math.cos(t)*(a+.24), y+math.sin(t)*(a+.24), 0, math.degrees(t)+90+r.uniform(-4, 4))
    else:
        cb = cabeceira if cabeceira is not None else lugares % 2 == 0 and lugares > 6 and L < lugares/2*.62; n = (lugares-(2 if cb else 0))//2; s = min(.68, (L-.25)/max(n, 1))
        for i in range(n):
            x = (i-(n-1)/2)*s
            for sy in (-1, 1): f(x, y+sy*(b+.26), 0, (180 if sy > 0 else 0)+r.uniform(-4, 4))
        if cb: f(-a-.26, y, 0, -90+r.uniform(-3, 3)); f(a+.26, y, 0, 90+r.uniform(-3, 3))
    C.colide(-a+.05, y-b+.05, 0, a-.05, y+b-.05, H)
    if centro: vaso_perfil(C, -.10, y, H, CILINDRO, "ceramica_crua", *Zn, 26, .85); ramos(C, -.10, y, H+.165, *Zn, 11, .40, .032, "folha", 4); bandeja(C, .36, y, H, 12, *Zn, .34, .22)

@peca(1.8, .42, 2.3)
def cristaleira(C, L, P, H, mat="carvalho", **k):
    """cristaleira de vidro bronze iluminada, com tacas e loucas"""
    n = max(2, round(L/.55)); W = L/n; C.ver("y", .006, 1, box(-L/2, .05, L/2, H), mat, *Zn, atlas="A4", dens=.8); C.cubo(-L/2, 0, 0, L/2, P-.03, .06, "laca_grafite", *Zn, sem="tb")
    for x in (-L/2, L/2-.025): C.cubo(x, 0, .06, x+.025, P-.03, H, mat, *Zn, sem="tb")
    C.cubo(-L/2, 0, H-.03, L/2, P-.03, H, mat, *Zn, sem="tc"); hs = np.linspace(.06, H-.45, 5)
    for j, h in enumerate(hs):
        C.cubo(-L/2+.025, 0, h, L/2-.025, P-.06, h+.022, mat, *Zn, sem="tlr"); fita(C, -L/2+.05, .03, h-.008, L/2-.05, .042, h-.001, (0, .10, h-.012), (L*.9, .03), 2.4, *Zn) if j else None
        for i in range(max(3, int(L/.16))):
            x = -L/2+.10+i*.155
            if x > L/2-.08: break
            if j in (2, 3): taca(C, x, P*.45, h+.022, *Zn)
            elif j == 1: C.add(torno([(.0001, 0), (.05, 0), (.065, .012), (.062, .012), (.0001, .006)], 20).mover(x, P*.45, h+.022+.014*(i % 3)), "ceramica", *Zn)
            elif j == 4 and i % 2 == 0: garrafa(C, x, P*.45, h+.022, *Zn, ("vinho", "garrafa_verde")[i % 4 // 2])
    vao_vidro(C, "y", P-.03, 1, -L/2, L/2, .06, H, n, *Zn); C.colide(-L/2, 0, 0, L/2, P, H)

# =============================================================================== cozinha
def _base(C, x0, x1, P, zb, mat, pedra, n=None, rodape=.10, sem="t"): armario(C, x0, 0, 0, x1, P-.04, zb-.04, "y+", n or max(1, round((x1-x0)/.5)), mat, *Zn, rodape=rodape, puxador="cava", tampo=1, sem="t")

@peca(2.6, .62, .90)
def bancada_cozinha(C, L, P, H, mat="carvalho", mat_aereo=None, pedra="granito", pia=None, cooktop_=None, aereo=True, altura_aereo=.70, forno=False, coifa=True, topo=None, janela=False, objetos=True, **k):
    """linha de cozinha: gabinete, pedra, frontao, armarios altos com luz, cuba e cooktop. pia/cooktop_: posicao x a partir do centro (None = automatico, False = sem). janela=True: sem armario alto"""
    aereo = aereo and not janela; _base(C, -L/2, L/2, P, H, mat, pedra); C.cubo(-L/2, 0, H-.04, L/2, P, H, pedra, *Zn, sem="t", dens=1.2); C.cubo(-L/2, 0, H, L/2, .015, H+(.10 if janela else .52), pedra, *Zn, sem="tb", dens=1)
    if pia is None: pia = -L/4 if cooktop_ is not False else 0
    if cooktop_ is None: cooktop_ = L/4 if L >= 1.9 else False
    if pia is not False: cuba(C, pia, P*.52, H-.10, .56, .38, *Zn, mat="inox", h=.103); torneira(C, pia, .09, H, 90, *Zn, .42, .22, "metal_preto")
    if aereo:
        z0, z1 = H+.52, topo or min(H+.52+altura_aereo, 2.3); armario(C, -L/2, 0, z0, L/2, .36, z1, "y+", max(1, round(L/.5)), mat_aereo or mat, *Zn, rodape=0, puxador="none", sem="t", col=False); fita(C, -L/2+.03, .10, z0-.009, L/2-.03, .112, z0-.001, (0, .10, z0-.012), (L*.92, .03), 9, *Zn)
    if cooktop_ is not False:
        cooktop(C, cooktop_, P*.52, H, 180, *Zn, .72, .48); panela(C, cooktop_+.18, P*.60, H+.046, 35, *Zn, "inox", .82)
        if coifa: 
            if aereo: C.cubo(cooktop_-.38, .02, H+.475, cooktop_+.38, .46, H+.518, "plastico_preto", *Zn, dens=1.1)
            else: C.cubo(cooktop_-.40, 0, H+.68, cooktop_+.40, .48, H+.73, "inox", *Zn, sem="t"); C.cubo(cooktop_-.14, 0, H+.73, cooktop_+.14, .26, 2.3, "inox", *Zn, sem="tbc")
        if forno: C.cubo(cooktop_-.30, P-.06, .14, cooktop_+.30, P-.035, .72, "tela_preta", *Zn, sem="t"); C.add(reta((cooktop_-.24, P-.005, .66), (cooktop_+.24, P-.005, .66), .009, 8), "inox", *Zn)
    if objetos:
        x = L/2-.22; poe(C, "wooden_cutting_board", x, .22, H, 80, *Zn, 1, False); vaso_bacia(C, -L/2+.16, .16, H, .06, *Zn, seed=5, h=.09); C.add(torno([(.0001, 0), (.026, 0), (.020, .06), (.026, .12), (.018, .16), (.0001, .185)], 18).mover(-L/2+.32, .14, H), "nogueira", *Zn)

@peca(1.8, .90, .92, costas=False)
def ilha(C, L, P, H, mat="laca_off", pedra="granito_veio", banquetas=3, cooktop_=False, pia=False, cascata=True, lado_banquetas="frente", **k):
    """ilha com tampo de pedra; banquetas no lado +y (frente). Reserve .55 m na frente para as banquetas"""
    armario(C, -L/2+.05, .02, 0, L/2-.05, P-.32, H-.06, "y-", max(2, round(L/.5)), mat, *Zn, tampo=1, sem="b", rodape=.10); C.cubo(-L/2, 0, H-.06, L/2, P, H, pedra, *Zn, dens=1.2)
    if cascata: C.cubo(-L/2, 0, 0, -L/2+.05, P, H-.06, pedra, *Zn, sem="bc"); C.cubo(L/2-.05, 0, 0, L/2, P, H-.06, pedra, *Zn, sem="bc")
    if cooktop_: cooktop(C, 0, P*.35, H, 0, *Zn, .86, .48); panela(C, .2, P*.35, H+.046, 25, *Zn, "ceramica_petroleo", 1.05)
    if pia: cuba(C, -L*.28, P*.35, H-.10, .5, .36, *Zn, mat="inox", h=.103); torneira(C, -L*.28, .06, H, 90, *Zn, .42, .22, "cromado")
    bandeja(C, L*.30, P*.55, H, 8, *Zn, .42, .28); vaso_bacia(C, L*.30-.08, P*.55, H+.012, .055, *Zn, seed=4, h=.05); caneca(C, L*.30+.08, P*.55, H+.012, *Zn, .036, .062, "ceramica", 60, "ceramica"); C.colide(-L/2, 0, 0, L/2, P, H)
    for i in range(banquetas): banqueta(C, (i-(banquetas-1)/2)*min(.60, L/banquetas), P+.14, 0, 180+(3, -4, 2, 5)[i % 4], *Zn)

@peca(.90, .72, 1.84)
def refrigerador(C, L, P, H, **k): geladeira(C, -L/2, 0, 0, L, P, *Zn, 0)

@peca(.65, .62, 2.3)
def torre_quente(C, L, P, H, mat="carvalho", **k):
    """forno e micro-ondas embutidos"""
    armario(C, -L/2, 0, 0, L/2, P, .72, "y+", 1, mat, *Zn, rodape=.10, puxador="none", sem="tc"); armario(C, -L/2, 0, 1.78, L/2, P, H, "y+", 1, mat, *Zn, rodape=0, puxador="none", sem="tb", col=False); C.cubo(-L/2, 0, .72, L/2, P-.02, 1.78, mat, *Zn, sem="tbc")
    for z0, z1 in ((.76, 1.32), (1.38, 1.74)): C.cubo(-L/2+.03, P-.02, z0, L/2-.03, P+.004, z1, "tela_preta", *Zn, sem="t"); C.add(reta((-L/2+.09, P+.035, z1-.05), (L/2-.09, P+.035, z1-.05), .008, 8), "inox", *Zn)

# =============================================================================== quartos
@peca(1.7, 2.15, 1.12)
def cama_casal(C, L, P, H, modelo="alada", est="tecido_greige", manta="manta", criados=True, pendentes=False, teto=2.7, rose=False, **k):
    """L = colchao (1.58 queen, 1.93 king) + folga. criados: mesas de cabeceira dos dois lados (somam ~1.0 m a largura). modelo: alada | simples"""
    w = L-.10
    if modelo == "alada": cama_alada(C, 0, .02, w, P-.04, 90, *Zn, 0, est, manta, 1, H, rose)
    else: cama(C, 0, .02, w, P-.04, 90, *Zn, 0, manta)
    if criados:
        for s in (-1, 1):
            a = s*(L/2+.06); x0, x1 = sorted((a, a+s*.46)); criado(C, "y", x0, 0, x1, .40, 0, "y+", *Zn); m = (x0+x1)/2
            if pendentes: pendente_u(C, m, .20, teto, 1.0, *Zn, 70 if s > 0 else 110, 6)
            else: abajur(C, m, .20, .50, *Zn)
            if s > 0: livro(C, m-.12, .27, .50, 20, *Zn, .13, .19)

@peca(1.0, 2.05, 1.0)
def cama_solteiro(C, L, P, H, manta="tecido_rose", criado_=True, lado=1, **k):
    """cama de solteiro com cabeceira estofada; criado de um lado (lado = 1 ou -1)"""
    cama_alada(C, 0, .02, L-.08, P-.04, 90, *Zn, 0, k.get("est", "tecido_greige"), manta, 2, H, False)
    if criado_: a = lado*(L/2+.06); x0, x1 = sorted((a, a+lado*.42)); criado(C, "y", x0, 0, x1, .38, 0, "y+", *Zn); abajur(C, (x0+x1)/2, .19, .50, *Zn)

@peca(3.2, .05, 2.7, alto=0)
def cabeceira_ripada(C, L, P, H, mat="ripado_cinza", luz=True, **k):
    """painel ripado atras da cama, de piso a teto, com luz no alto"""
    ripado(C, "y", 0, 1, -L/2, L/2, 0, H, mat, *Zn, .098, .066, .032, mat if mat == "ripado_cinza" else "fundo_ripado")
    if luz: fita(C, -L/2, .035, H-.012, L/2, .055, H-.004, (0, .11, H-.03), (L*.96, .04), 14, *Zn, dire=(0, -.35, -1))

@peca(2.4, .60, 2.5)
def guarda_roupa(C, L, P, H, mat="laca_off", portas=None, puxador="perfil", vidro=False, **k):
    """roupeiro de piso a teto; vidro=True: portas bronze e interior iluminado"""
    if vidro: return closet_modulo(C, L, P, H, mat=mat, **k)
    armario(C, -L/2, 0, 0, L/2, P, H, "y+", portas or max(2, round(L/.5)), mat, *Zn, puxador=puxador, sem="tb")

@peca(2.0, .55, 2.5)
def closet_modulo(C, L, P, H, mat="carvalho", vidro=True, **k):
    """marcenaria aberta (ou com vidro bronze): gavetas, cabides, prateleiras iluminadas e roupas"""
    n = max(1, round(L/.62)); e = .02; W = (L-e)/n; r = np.random.default_rng(int(L*77)); f = P-.05; q = dict(dens=.9); C.cubo(-L/2, 0, 0, L/2, P, .07, mat, *Zn, sem="tb", **q); C.cubo(-L/2, 0, H-.03, L/2, P, H, mat, *Zn, sem="t", **q); C.ver("y", .006, 1, box(-L/2, .07, L/2, H-.03), mat, *Zn, atlas="A4", dens=.8)
    for i in range(n+1): a = -L/2+i*W; C.cubo(a, 0, .07, a+e, P, H-.03, mat, *Zn, sem="tbc", **q)
    for i in range(n):
        a, b = -L/2+i*W+e, -L/2+(i+1)*W; m = (a+b)/2; cab = i % 3 != 0 or n == 1
        for g in range(3): C.cubo(a+.003, f-.02, .075+g*.207, b-.003, f, .075+(g+1)*.207-.012, mat, *Zn, sem="t", **q)
        C.cubo(a, 0, .70, b, f, .72, mat, *Zn, sem="tlr", **q); hs = [h for h in ((H-.44,) if cab else (1.12, 1.50, 1.88, H-.44)) if .9 < h <= H-.3]
        for h in hs: C.cubo(a, 0, h, b, f, h+e, mat, *Zn, sem="tlr", **q); C.add(cx(a, f-.018, h-.008, b, f-.006, h-.001, sub=.4), "led_quente", *Zn, "E")
        if cab: roupas(C, "x", a, b, P/2, H-.56, *Zn, int(r.integers(99)), (.75, 1.10))
        else:
            for h in [.70]+hs[:-1]: C.add(junta([cx(m-.15, P/2-.13, h+e+t*.045, m+.15, P/2+.13, h+e+t*.045+.04, .016, 2, .12) for t in range(int(r.integers(2, 5)))]), ["roupa_a", "roupa_b", "roupa_c", "roupa_d"][r.integers(4)], *Zn)
        C.add(cx(m-.15, P/2-.13, H-.42, m+.15, P/2+.13, H-.42+r.uniform(.12, .19), .008, 1, .2), ["couro_caramelo", "laca_grafite", "papel"][r.integers(3)], *Zn); C.luz(tipo="area", pos=(m, f-.02, H*.65), tam=(W*.8, 1.4), pot=4.5, cor="quente", dire=(0, -1, -.15))
    if vidro: vao_vidro(C, "y", P-.03, 1, -L/2, L/2, .07, H, n, *Zn)
    C.colide(-L/2, 0, 0, L/2, P, H)

@peca(1.3, .55, .75)
def escrivaninha(C, L, P, H, mat="carvalho_claro", tela=True, cadeira=True, prateleira_=True, **k):
    """bancada de trabalho com monitor, cadeira e prateleira"""
    C.cubo(-L/2, 0, H-.035, L/2, P, H, mat, *Zn, sem="t", dens=1.2, rot=True); armario(C, L/2-.42, 0, 0, L/2-.02, P-.03, H-.035, "y+", 1, "laca_off", *Zn, puxador="none", sem="tc", zdiv=[.30, .52]); C.cubo(-L/2, 0, 0, -L/2+.035, P-.02, H-.035, mat, *Zn, sem="tbc"); C.colide(-L/2, 0, 0, L/2, P, H)
    if tela: monitor(C, -.10, .20, H, 90, *Zn)
    if cadeira: cadeira_esc(C, -.10, P+.10, 0, 180, *Zn)
    if prateleira_: C.cubo(-L/2, 0, 1.55, L/2, .24, 1.585, mat, *Zn, sem="t"); livros(C, -L/2+.08, .12, 1.585, 9, *Zn, "x", 7); vaso_bacia(C, L/2-.2, .12, 1.585, .07, *Zn, "ceramica_crua", 12)

@peca(1.2, .45, .78)
def penteadeira(C, L, P, H, mat="carvalho_claro", **k):
    C.cubo(-L/2, 0, H-.14, L/2, P, H, mat, *Zn, sem="t", dens=1.1, rot=True); C.cubo(-L/2, 0, 0, -L/2+.03, P, H-.14, mat, *Zn, sem="tbc"); C.cubo(L/2-.03, 0, 0, L/2, P, H-.14, mat, *Zn, sem="tbc"); espelho_led(C, "y", 0, 0, 1, H+.08, H+.98, .75, *Zn, 14); C.add(junta([placa(superelipse(.20, .20, 2.4, 36), .30, .46, .05), torno([(.0001, 0), (.15, 0), (.13, .03), (.10, .30), (.0001, .30)], 24)]).mover(0, P+.02, 0), "tecido_rose", *Zn); C.colide(-L/2, 0, 0, L/2, P, H)
    frascos(C, ((-.42*L, .16, H, .024, .13, "vidro_ambar", "latao"), (-.35*L, .20, H, .03, .05, "ceramica_crua", "latao"), (.40*L, .15, H, .022, .16, "tecido_rose_liso", "ceramica")), *Zn)

@peca(1.2, .65, .9)
def berco(C, L, P, H, mat="laca_off", **k):
    """berco gradeado"""
    g = [caixa(.05, .05, H, .006, 1, .3).mover(sx*(L/2-.03), y, 0) for sx in (-1, 1) for y in (.03, P-.03)]+[cx(-L/2+.05, y-.015, z, L/2-.05, y+.015, z+.04) for y in (.03, P-.03) for z in (.28, H-.05)]+[reta((x, y, .30), (x, y, H-.04), .008, 8, 1) for y in (.03, P-.03) for x in np.arange(-L/2+.12, L/2-.08, .085)]+[cx(sx*(L/2-.03)-.012, .05, .28, sx*(L/2-.03)+.012, P-.05, H) for sx in (-1, 1)]
    C.add(junta(g), mat, *Zn); C.add(cx(-L/2+.06, .06, .34, L/2-.06, P-.06, .48, .04, 3, .12), "lencol", *Zn); C.add(almofada(.30, .22, .07).mover(-L/2+.24, P/2, .50), "tecido_rose", *Zn); C.colide(-L/2, 0, 0, L/2, P, H)

# =============================================================================== banho e servico
@peca(1.0, .50, .88)
def bancada_banho(C, L, P, H, pedra="quartzo", gab="laca_fendi", cubas=1, espelho_=True, altura_espelho=1.6, **k):
    """bancada suspensa com cuba(s), torneira, espelho com moldura de luz e frascos"""
    bancada(C, -L/2, 0, L/2, P, 0, "y+", *Zn, pedra, gab, max(1, round(L/.5)), .46, .06, H); C.cubo(-L/2, 0, H, L/2, .015, H+.09, pedra, *Zn, sem="tb", dens=1)
    for i in range(cubas): x = (i-(cubas-1)/2)*L/cubas; cuba(C, x, P*.56, H, min(.44, L*.55), .36, *Zn, h=.115); torneira(C, x, .06, H, 90, *Zn, .26, .15, "cromado")
    if espelho_: espelho_led(C, "y", 0, 0, 1, H+.12, min(H+.12+altura_espelho, 2.5), max(.45, L-.08), *Zn, 18)
    if L > .8: vaso_perfil(C, -L/2+.13, .20, H, CILINDRO, "ceramica_crua", *Zn, 18, .55); ramos(C, -L/2+.13, .20, H+.12, *Zn, 9, .20, .022, "folha", 6, .6, 9); frascos(C, ((L/2-.12, .16, H, .022, .12, "vidro_ambar", "latao"), (L/2-.18, .22, H, .030, .035, "ceramica_crua", "ceramica_crua")), *Zn)

@peca(.42, .66, .80)
def vaso_sanitario(C, L, P, H, **k):
    """bacia com caixa acoplada, papeleira e lixeira"""
    bacia(C, 0, 0, 0, 90, *Zn); C.add(cx(.24, .04, 0, .42, .22, .27, .010, 2, .2), "plastico_preto", *Zn) if k.get("lixeira", True) else None

@peca(1.3, .90, 2.15)
def box_banho(C, L, P, H, vao=None, nicho=True, lado="esq", porta=.6, **k):
    """area do chuveiro no fundo: o vidro fecha a frente (y = P) e a ducha fica na parede de y = 0. porta: largura livre para entrar"""
    a, b = (-L/2, P), (L/2, P); a, b = (a, b) if lado == "esq" else (b, a); box_vidro(C, a, b, 0, H, *Zn, vao or max(.3, L-porta)); chuveiro_q(C, 0, 0, 0, 0, 1, *Zn); C.cubo(-L/2, P-.02, 0, L/2, P+.02, .02, "quartzo", *Zn, sem="blr")
    if nicho: x = L/2-.32; C.cubo(x-.18, .001, 1.05, x+.18, .10, 1.07, "quartzo", *Zn, sem="t"); frascos(C, ((x-.10, .05, 1.07, .026, .15, "vaso_preto", "metal_preto"), (x, .05, 1.07, .022, .17, "ceramica", "ceramica_petroleo"), (x+.09, .05, 1.07, .028, .18, "couro_caramelo", "ceramica_crua")), *Zn)

@peca(1.7, .80, .58, costas=False)
def banheira(C, L, P, H, **k):
    """banheira solta oval"""
    y = P/2; n = 48; s = []
    for a, b, z in ((L*.40, P*.34, 0), (L*.44, P*.40, .10), (L*.485, P*.47, H*.8), (L*.5, P*.5, H), (L*.48, P*.47, H), (L*.45, P*.43, H*.8), (L*.38, P*.34, .16), (.001, .001, .14)): q = superelipse(a, b, 2.4, n); s.append(np.column_stack([q, np.full(n, z)]))
    P_ = np.stack([np.concatenate([q, q[:1]]) for q in s]).reshape(-1, 3); C.add(suaviza(Malha(P_, np.zeros_like(P_), P_[:, :2], grade_idx(len(s), n+1, True))).mover(0, y, 0), "ceramica", *Zn); C.colide(-L/2, 0, 0, L/2, P, H); C.add(junta([tubo([(L*.5+.06, y, 0), (L*.5+.06, y, .92), (L*.5+.02, y, .98), (L*.5-.12, y, .96)], .013, 10)]), "metal_preto", *Zn)

@peca(.6, .08, .6, alto=0)
def toalheiro(C, L, P, H, z=1.1, **k): toalha(C, "y", 0, 0, 1, z, *Zn)

@peca(1.8, .60, .90)
def lavanderia(C, L, P, H, mat="laca_off", pedra="quartzo", aereo=True, **k):
    """lava e seca, tanque, bancada e armario alto"""
    m = L/2-.64; C.cubo(-L/2, 0, H-.04, L/2, P, H, pedra, *Zn, sem="t", dens=1.1); C.add(cx(m+.02, .02, .01, L/2-.01, P-.02, H-.045, .012, 2, .3), "laca_branca", *Zn); c = (m+L/2)/2
    C.add(torno([(.17, 0), (.215, 0), (.22, .02), (.20, .035), (.165, .02)], 36).graus(-90, "x").mover(c, P-.02, .42), "cromado", *Zn); C.add(torno([(.17, .012), (.10, .03), (.0001, .035)], 32).graus(-90, "x").mover(c, P-.02, .42), "tela_preta", *Zn)
    if m > -L/2+.35: armario(C, -L/2, 0, 0, m, P-.03, H-.04, "y+", max(1, round((m+L/2)/.5)), mat, *Zn, sem="t", tampo=1, puxador="none"); x = (-L/2+m)/2; cuba(C, x, P*.52, H-.20, .50, .42, *Zn, mat="inox", h=.205); torneira(C, x, .07, H, 90, *Zn, .32, .20, "cromado")
    if aereo: armario(C, -L/2, 0, 1.50, L/2, .34, 2.28, "y+", max(2, round(L/.5)), k.get("mat_aereo", "carvalho"), *Zn, rodape=0, puxador="none", sem="t", col=False)
    poe(C, "wicker_basket_01", c, P*.45, H, 90, *Zn, .9, False); C.colide(-L/2, 0, 0, L/2, P, H)

@peca(1.2, .40, 2.1)
def armario_alto(C, L, P, H, mat="laca_branca", **k): armario(C, -L/2, 0, 0, L/2, P, H, "y+", max(1, round(L/.5)), mat, *Zn, puxador="perfil", sem="tb")

@peca(1.4, .37, 2.0)
def prateleiras(C, L, P, H, mat="carvalho", **k):
    """despensa/deposito"""
    r = np.random.default_rng(2)
    for h in np.linspace(.35, H-.05, 5):
        C.cubo(-L/2, 0, h, L/2, P, h+.025, mat, *Zn, sem="t"); x = -L/2+.12
        while x < L/2-.1: q = r.uniform(.05, .08); a = r.uniform(.10, .24); C.add(cilindro(q, a, 16).mover(x, P*.5, h+.025), ["ceramica", "ceramica_crua", "vidro_ambar", "couro_caramelo", "laca_off"][r.integers(5)], *Zn); x += q*2+r.uniform(.03, .10)
    C.colide(-L/2, 0, .3, L/2, P, H)

# =============================================================================== externos
@peca(.70, 1.95, .8, costas=False)
def espreguicadeira_(C, L, P, H, **k): espreguicadeira(C, 0, P/2, 0, 180, k.get("encosto", 35))
CAT["espreguicadeira"] = CAT.pop("espreguicadeira_")

@peca(.5, .5, 2.6, costas=False, alto=0)
def guarda_sol(C, L, P, H, raio=1.25, **k): guardasol(C, 0, P/2, 0, raio)

@peca(1.3, .65, 2.4)
def churrasqueira(C, L, P, H, mat="marmore_marrom", pedra="granito", **k):
    """churrasqueira revestida, com grelha, brasa e coifa ate a altura H"""
    X, Y = L/2, P; C.cubo(-X, 0, 0, X, Y, .66, mat, *Zn, sem="tbc"); C.cubo(-X-.02, 0, .66, X+.02, Y+.03, .92, pedra, *Zn, sem="t"); C.cubo(-X, 0, .92, -X+.10, Y, 1.52, pedra, *Zn, sem="tbc", mats={"r": "tijolo"}); C.cubo(X-.10, 0, .92, X, Y, 1.52, pedra, *Zn, sem="tbc", mats={"l": "tijolo"}); C.ver("y", .10, 1, box(-X+.10, .92, X-.10, 1.52), "tijolo", *Zn, atlas="A4")
    C.cubo(-X, 0, 1.52, X, Y, 1.70, pedra, *Zn, sem="tc", mats={"b": "tijolo"}); C.cubo(-X, 0, 1.70, X, Y, H, mat, *Zn, sem="tb"); S = [reta((x, .12, h), (x, Y-.02, h+.015), .005, 6) for h in (1.08, 1.30) for x in np.arange(-X+.14, X-.12, .075 if h < 1.1 else .22)]+[reta((-X+.12, Y-.03, h-.008), (X-.12, Y-.03, h-.008), .007, 6) for h in (1.08, 1.30)]; C.add(junta(S), "inox", *Zn); r = np.random.default_rng(1)
    br = [esfera(r.uniform(.022, .042), 7, 5).mover(r.uniform(-X+.16, X-.16), r.uniform(.18, Y-.12), .935+r.random()*.03) for _ in range(70)]; C.add(junta(br[:46]), "vaso_preto", *Zn); C.add(junta(br[46:]), "bronze_brasa", *Zn, "E"); C.luz(tipo="ponto", pos=(0, Y*.5, 1.04), pot=5, cor="brasa", raio=.1); C.colide(-X, 0, 0, X, Y, H)

@peca(1.85, 4.4, 1.35, costas=False)
def automovel(C, L, P, H, pintura="pintura_azul", **k):
    """automovel conceito generico (CC BY 4.0), frente para +y"""
    carro(C, 0, P/2, 0, 180+k.get("giro", 0), pintura)

@peca(.45, .45, 1.5, costas=False, alto=.9)
def planta_vaso(C, L, P, H, especie="pachira", mat="ceramica_crua", **k):
    """especie: pachira | figueira | folhagem | palmeira | anturio"""
    e = {"pachira": (["pachira_aquatica_01_bark_c", "pachira_aquatica_01_leaves_c"], .95), "figueira": (["pachira_aquatica_01_bark_d", "pachira_aquatica_01_leaves_d"], .85), "folhagem": ("calathea_orbifolia_01_a", 1.15), "anturio": ("anthurium_botany_01_a", 1.1), "samambaia": ("fern_02_b", .8)}
    if especie == "palmeira":
        from paisagismo import bananeira
        vaso(C, 0, P/2, 0, .19, .40, "fern_02_a", *Zn, .5, 0, mat); C.add(bananeira(H*.75, np.random.default_rng(3)).mover(0, P/2, .34), "folha_palma", *Zn)
    else: vaso(C, 0, P/2, 0, L*.40, .36, *Zn_planta(e[especie]), k.get("giro", 40), mat)
def Zn_planta(e): return (e[0], None, None, e[1])

@peca(1.0, .5, 1.0, costas=False)
def objeto(C, L, P, H, nome="wicker_basket_01", esc=1.0, **k):
    """qualquer modelo do acervo pelo nome da parte (veja acervo.ALVO)"""
    import acervo
    ok = [n for v in acervo.ALVO.values() for n in v]
    if nome not in ok: from casa import Erro; raise Erro(f"objeto '{nome}' nao existe no acervo. Opcoes: {', '.join(ok)}")
    poe(C, nome, 0, P/2, 0, 0, *Zn, esc)

# =============================================================================== luminarias (z = altura do teto do ambiente)
@peca(.1, .1, 0, costas=False, alto=0, teto=True)
def spot_embutido(C, L, P, H, pot=13, ang=90, **k): spot_quadrado(C, 0, 0, 0, *Zn, pot, ang)
@peca(.1, .1, 0, costas=False, alto=0, teto=True)
def pendente(C, L, P, H, modelo="tubo", queda=1.0, pot=None, **k):
    """modelo: tubo | rattan | globos | u; queda: distancia do teto ate a luminaria"""
    f = {"tubo": pendente_tubo, "rattan": pendente_rattan, "globos": pendente_globos, "u": pendente_u}[modelo]; a = {} if pot is None else {"pot": pot}; f(C, 0, 0, 0, -queda, *Zn, **a)
@peca(2.0, .05, 0, costas=False, alto=0, teto=True)
def perfil_led(C, L, P, H, pot=9, **k): rasgo(C, [(-L/2, 0), (L/2, 0)], 0, *Zn, .045, pot)
@peca(.18, .06, 0, alto=0)
def arandela_parede(C, L, P, H, z=1.7, modelo="disco", pot=6, **k):
    """modelo: disco (halo) | facho (luz para cima e para baixo)"""
    if modelo == "facho": arandela(C, "y", 0, 0, 1, z, pot, *Zn)
    else: arandela_disco(C, "y", 0, 0, 1, z, *Zn, pot)
