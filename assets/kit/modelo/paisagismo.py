"""Paisagismo: gerador de plantas (folhas, palmeiras, arbustos, cercas, trepadeiras), jardins automaticos e arvores do entorno (instanciadas)."""
import math
import numpy as np
import acervo
from geo import Malha, caixa, cx, grade_idx, junta, suaviza, tubo, torno, disco
import casa as K
from casa import AMB, DEC, PAV, VAOS, polys
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union

def fita_folha(L, w, curva, ang, seg=5, dobra=.25, torce=0.0, ponta=1.0):
    """Folha/lamina: nasce na origem no plano xz (azimute 0), inclinacao inicial ang (graus) e curvatura (graus ate a ponta)."""
    t = np.linspace(0, 1, seg+1); a = np.radians(ang - curva*t); dx = np.concatenate([[0], np.cumsum(np.cos((a[1:]+a[:-1])/2)*L/seg)]); dz = np.concatenate([[0], np.cumsum(np.sin((a[1:]+a[:-1])/2)*L/seg)])
    ww = w*np.maximum(np.sin(np.pi*np.clip(t*.86+.10, 0, 1)), 0)**.8; ww[-1] *= .05*ponta
    P, UV = [], []
    for i in range(seg+1):
        n = np.array([-math.sin(a[i]), 0, math.cos(a[i])])
        for s in (-1, 0, 1): P.append(np.array([dx[i], s*ww[i]/2, dz[i]]) + n*(dobra*abs(s)*ww[i]/2)); UV.append((s*.5+.5, t[i]))
    m = Malha(np.array(P), np.zeros((len(P), 3)), np.array(UV), grade_idx(seg+1, 3)); return suaviza(m)

def roseta(n, L, w, r, curva=(20, 60), ang=(20, 80), seg=5, dobra=.3):
    ms = []
    for i in range(n):
        k = i/max(n-1, 1); a = ang[1] + (ang[0]-ang[1])*k; ms.append(fita_folha(L*r.uniform(.75, 1.1)*(.65+.35*math.sin(math.pi*(.25+.6*k))), w, r.uniform(*curva)*(.4+.6*k), a+r.uniform(-7, 7), seg, dobra).mover(.02).rot(i*2.39996+r.uniform(-.15, .15)))
    return junta(ms)

def palmeira(alt, nf, L, r):
    """Palmeira de estipe unico: folhas pinadas arqueadas."""
    z = np.linspace(0, alt, 9); cv = np.stack([.10*np.sin(z/alt*1.6), .05*np.sin(z/alt*2.2), z], 1); ms = []
    pf = tubo(cv, .085, 14); s = (pf.P[:, 2]/alt); c = np.stack([np.interp(pf.P[:, 2], z, cv[:, 0]), np.interp(pf.P[:, 2], z, cv[:, 1])], 1); k = (1.35-.45*s+.25*np.exp(-s*9))[:, None]; pf.P[:, :2] = c+(pf.P[:, :2]-c)*k
    topo = cv[-1]; verdes = [torno([(.10, 0), (.115, .15), (.09, .5), (.05, .75), (.0001, .8)], 14).mover(topo[0], topo[1], topo[2]-.05)]; fr = []
    for i in range(nf):
        q = i/(nf-1); a0 = 82-62*q+r.uniform(-5, 5); cur = 70+35*q; l = L*r.uniform(.88, 1.08); n = 12; t = np.linspace(0, 1, n+1); a = np.radians(a0-cur*t**1.25); X = np.concatenate([[0], np.cumsum(np.cos(a[1:])*l/n)]); Z = np.concatenate([[0], np.cumsum(np.sin(a[1:])*l/n)]); R = np.stack([X, 0*X, Z], 1); az = i*2.39996
        g = [tubo(R, .012, 5)]
        for tt in np.linspace(.16, .985, 25):
            px, pz = np.interp(tt, t, X), np.interp(tt, t, Z); aa = np.interp(tt, t, a); lf = .56*math.sin(math.pi*(tt*.80+.14))**.7
            for sg in (-1, 1): f = fita_folha(lf, .036, 52, 14+r.uniform(-6, 6), 2, .35); f.rot(sg*math.radians(62-24*tt)).rot(-(aa), "y").mover(px, 0, pz); g.append(f)
        fr.append(junta(g).rot(az).mover(topo[0], topo[1], topo[2]+.55))
    return pf, junta(verdes+fr)

def touceira(n, h, r, abre=55):
    ms = []
    for i in range(n): f = fita_folha(h*r.uniform(.7, 1.15), .012, r.uniform(40, 95), r.uniform(90-abre, 88), 4, .1).mover(r.uniform(0, .05)); ms.append(f.rot(r.uniform(0, 6.283)))
    return junta(ms)

def cartoes(P, N, tam, r, incl=.8, mistura=.75):
    """Cartoes de folhagem (quads) centrados em P; normais suavizadas para fora."""
    n = len(P); d = r.normal(size=(n, 3)); f = N*incl+d*.55; f /= np.linalg.norm(f, axis=1, keepdims=True); up = np.tile([0, 0, 1.], (n, 1))+r.normal(size=(n, 3))*.45; u = np.cross(up, f); u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(f, u); s = tam*r.uniform(.75, 1.25, n)[:, None]/2
    Q = np.stack([P-u*s-v*s, P+u*s-v*s, P+u*s+v*s, P-u*s+v*s], 1).reshape(-1, 3); nn = np.repeat(N, 4, 0)*mistura+np.repeat(f, 4, 0)*(1-mistura); nn /= np.linalg.norm(nn, axis=1, keepdims=True)
    uv = np.tile([[0, 0], [1, 0], [1, 1], [0, 1.]], (n, 1)); i = np.arange(n)[:, None]*4; return Malha(Q, nn, uv, np.concatenate([i+[0, 1, 2], i+[0, 2, 3]], 0))

def cerca(x0, x1, y, z, h, e, dens, r):
    """Cerca viva podada: nucleo + cartoes na superficie."""
    A = [((x1-x0)*h, 0), ((x1-x0)*h, 1), ((x1-x0)*e, 2), (e*h, 3), (e*h, 4)]; P, N = [], []
    for a, k in A:
        n = int(a*dens); u, v = r.random(n), r.random(n)
        if k < 2: s = -1 if k == 0 else 1; P.append(np.stack([x0+u*(x1-x0), np.full(n, y+s*e/2), z+v*h], 1)); N.append(np.tile([0, s, .35], (n, 1)))
        elif k == 2: P.append(np.stack([x0+u*(x1-x0), y+(v-.5)*e, np.full(n, z+h)], 1)); N.append(np.tile([0, 0, 1.], (n, 1)))
        else: s = -1 if k == 3 else 1; P.append(np.stack([np.full(n, x0 if s < 0 else x1), y+(u-.5)*e, z+v*h], 1)); N.append(np.tile([s, 0, .3], (n, 1)))
    P, N = np.concatenate(P), np.concatenate(N); N = N/np.linalg.norm(N, axis=1, keepdims=True); P = P+r.normal(0, .025, P.shape); return cartoes(P, N, .24, r)

def arvore(alt, copa, r, ncart, tam, vert=.8, galhos=7):
    """Arvore: tronco e galhos em tubo + copa de cartoes distribuidos em lobos."""
    h0 = alt*.36; ms = [tubo([(0, 0, -.3), (.03, .02, h0*.5), (.05, -.03, h0), (.02, .04, alt*.62)], .13*alt/7, 10)]; lob = []
    for i in range(galhos):
        a = i*2.39996+r.uniform(-.3, .3); k = i/(galhos-1); R = copa*(.62-.22*k)*r.uniform(.8, 1.15); zt = h0*1.05+(alt-h0)*(.22+.62*k); p = np.array([R*math.cos(a), R*math.sin(a), zt]); z0 = h0*(.75+.5*k)
        ms.append(tubo([(.04, 0, z0), (p[0]*.45, p[1]*.45, z0+(zt-z0)*.55), tuple(p)], .055*alt/7*(1-.4*k), 6)); lob.append((p, copa*r.uniform(.42, .56)))
    lob.append((np.array([0, 0, alt-copa*.42]), copa*.52)); lob.append((np.array([0, 0, alt*.66]), copa*.6)); P, N = [], []; W = np.array([l[1]**2 for l in lob]); W /= W.sum()
    for (c, rl), w in zip(lob, W):
        n = int(ncart*w); d = r.normal(size=(n, 3)); d[:, 2] = d[:, 2]*.9+.25; d /= np.linalg.norm(d, axis=1, keepdims=True); q = c+d*(rl*r.uniform(.62, 1.02, n)**.5)[:, None]*np.array([1, 1, vert]); P.append(q); N.append(d)
    P, N = np.concatenate(P), np.concatenate(N); C = np.array([0, 0, alt*.68]); G = (P-C)/np.array([copa, copa, alt*.34]); G /= np.linalg.norm(G, axis=1, keepdims=True); N = N*.55+G*.6; N /= np.linalg.norm(N, axis=1, keepdims=True); return junta(ms), cartoes(P, N, tam, r)

def macico(C, itens, zona="ext", camada="ext"):
    for nome, x, y, z, rot, esc in itens:
        for mt, m in acervo.pega(nome): C.add(m.escala(esc).graus(rot).mover(x, y, z), mt, zona, camada)

def palmeira_imperial(alt, cap, nf, L, r):
    """Palmeira-real: estipe cinza anelado, capitel verde liso e coroa de folhas pinadas longas. Devolve (estipe, capitel, folhas)."""
    z = np.linspace(0, alt, 25); q = z/alt; R = .150*(1.18-.30*q+.34*np.exp(-q*11)+.10*np.exp(-((q-.42)/.22)**2))*(1+.018*np.cos(z*2*math.pi/.24)); cv = np.stack([.05*np.sin(q*2.1), .04*np.sin(q*1.4), z], 1); est = tubo(cv, R, 16)
    t = cv[-1]; pc = [(.118, 0), (.150, .10), (.152, .35), (.125, cap*.55), (.092, cap*.85), (.070, cap)]; ca = torno(pc, 16).mover(t[0], t[1], alt-.02); fr = []
    for i in range(nf):
        k = i/(nf-1); a0 = 80-70*k+r.uniform(-5, 5); cur = 62+40*k; l = L*r.uniform(.90, 1.08); n = 10; s = np.linspace(0, 1, n+1); a = np.radians(a0-cur*s**1.3); X = np.concatenate([[0], np.cumsum(np.cos(a[1:])*l/n)]); Z = np.concatenate([[0], np.cumsum(np.sin(a[1:])*l/n)]); az = i*2.39996
        g = [tubo(np.stack([X, 0*X, Z], 1), np.linspace(.022, .005, n+1), 5)]
        for tt in np.linspace(.14, .99, 27):
            px, pz, aa = np.interp(tt, s, X), np.interp(tt, s, Z), np.interp(tt, s, a); lf = .66*math.sin(math.pi*(tt*.78+.16))**.6
            for sg in (-1, 1): f = fita_folha(lf*r.uniform(.9, 1.1), .052, 66, 18+r.uniform(-16, 12), 2, .35); f.rot(sg*math.radians(66-26*tt)).rot(-aa, "y").mover(px, 0, pz); g.append(f)
        fr.append(junta(g).rot(az).mover(t[0], t[1], alt+cap-.10))
    lanca = [fita_folha(1.5, .05, 8, 86, 3, .5).rot(a) for a in (0, 2.1, 4.2)]; return est, ca, junta(fr+[m.mover(t[0], t[1], alt+cap-.1) for m in lanca])

def bananeira(L, r):
    """Folhas largas e eretas (estrelitzia/helicônia) para vasos."""
    ms = []
    for i in range(8):
        k = i/7; a = 86-38*k+r.uniform(-4, 4); l = L*(.62+.38*k)*r.uniform(.85, 1.1); h = l*.42; az = i*2.39996+r.uniform(-.2, .2); ha = math.radians(a); p = np.array([[0, 0, 0], [math.cos(ha)*h*.5, 0, math.sin(ha)*h*.5], [math.cos(ha)*h, 0, math.sin(ha)*h]]); g = junta([tubo(p, .007, 5), fita_folha(l*.66, .17, 44+18*k, a, 7, .30).mover(p[-1][0], 0, p[-1][2])]); ms.append(g.rot(az))
    return junta(ms)

def arvoreta(alt, copa, r, ncart, tam, ntr=5):
    """Arvore pequena de troncos multiplos (jardim da entrada)."""
    ms, P, N = [], [], []
    for i in range(ntr):
        a = i*2*math.pi/ntr+r.uniform(-.3, .3); R = copa*r.uniform(.40, .62); h = alt*r.uniform(.60, .80); t = np.linspace(0, 1, 7); q = np.stack([math.cos(a)*(.05+R*t**1.7)+.03*np.sin(t*7+i), math.sin(a)*(.05+R*t**1.7)+.03*np.cos(t*6+i), h*t], 1); ms.append(tubo(q, np.linspace(.036, .012, 7), 7))
        for b in range(3): u = .5+.16*b; p0 = np.array([np.interp(u, t, q[:, k]) for k in range(3)]); aa = a+r.uniform(-1.4, 1.4); p1 = p0+np.array([math.cos(aa)*copa*.34, math.sin(aa)*copa*.34, alt*.20]); ms.append(tubo([p0, (p0+p1)/2+[0, 0, .05], p1], [.013, .010, .005], 5))
    n = ncart; d = r.normal(size=(n, 3)); d[:, 2] = d[:, 2]*.8+.15; d /= np.linalg.norm(d, axis=1, keepdims=True); lob = 1+.16*np.sin(d[:, 0]*5+1)*np.cos(d[:, 1]*5)+.10*np.sin(d[:, 2]*7); P = np.array([0, 0, alt*.72])+d*(r.uniform(.45, 1.0, n)**.45*lob)[:, None]*np.array([copa, copa, alt*.30]); return junta(ms), cartoes(P, d, tam, r, .7)

def trepadeira(pts, esp, dens, r, tam=.22):
    """Massa de trepadeira sobre muro: pts = [(x, y, z0, z1)] ao longo da linha; projeta 'esp' para +x."""
    P, N = [], []
    for (xa, ya, a0, a1), (xb, yb, b0, b1) in zip(pts[:-1], pts[1:]):
        L = math.hypot(xb-xa, yb-ya); n = int(L*((a1-a0)+(b1-b0))/2*dens); u, v = r.random(n), r.random(n); x, y = xa+(xb-xa)*u, ya+(yb-ya)*u; z0, z1 = a0+(b0-a0)*u, a1+(b1-a1)*u; z = z0+(z1-z0)*v; bo = esp*(.55+.45*np.sin(y*2.3+z*1.7)*np.cos(z*2.9-y*1.1)+.25*np.sin(y*6+z*5)); P.append(np.stack([x+np.maximum(bo, .05)*r.uniform(.7, 1, n), y, z], 1)); N.append(np.stack([np.ones(n), r.normal(0, .5, n), r.uniform(0, .9, n)], 1))
        m = int(L*dens*.5); u = r.random(m); P.append(np.stack([xa+(xb-xa)*u+r.uniform(-.12, esp*.7, m), ya+(yb-ya)*u, a1+(b1-a1)*u+r.uniform(-.05, .16, m)], 1)); N.append(np.tile([.3, 0, 1.], (m, 1)))
    P, N = np.concatenate(P), np.concatenate(N); N /= np.linalg.norm(N, axis=1, keepdims=True); return cartoes(P, N, tam, r)

def espeto(C, x, y, zz, d, p, ang=85):
    """Espeto de jardim: refletor embutido no verde."""
    e = "ext"; C.add(junta([tubo([(x, y, zz-.02), (x, y, zz+.14)], .009, 8), torno([(.0001, .11), (.032, .115), (.036, .19), (.030, .19), (.0001, .185)], 14).mover(x, y, zz)]), "metal_preto", e, e); C.add(disco(.029, 12).mover(x, y, zz+.187), "led_quente", e, e, "E"); C.luz(tipo="spot", pos=(x, y, zz+.20), dire=d, ang=ang, pot=p, cor="quente", raio=.03, mist=.8)

# ------------------------------------------------------------------ colocacao
def planta(C, q, r):
    """item de decoracao.plantas: {"tipo", "em": [x, y], "esc"?, ...}"""
    from externos import solo
    from pecas import moita
    t = q["tipo"]; e = "ext"; s = q.get("esc", 1.0); x, y = q.get("em", (0, 0)); z = q.get("z", solo(x, y))-.02; sd = int(abs(x*31+y*17)*10) % 997; g = q.get("giro", sd % 360)
    if t == "palmeira": a, f = palmeira(q.get("alt", 2.4)*s, 13, 1.7*s, r); C.add(a.mover(x, y, z), "tronco_palma", e, e); C.add(f.mover(x, y, z), "folha_palma", e, e); C.colide(x-.15, y-.15, z, x+.15, y+.15, z+3)
    elif t == "palmeira_imperial":
        for m, mt in zip(palmeira_imperial(q.get("alt", 6.5)*s, 1.25, 15, 2.55, r), ("tronco_palma", "capitel_palma", "folha_palma")): C.add(m.graus(g).mover(x, y, z), mt, e, e)
        C.colide(x-.22, y-.22, z, x+.22, y+.22, z+5)
    elif t == "arvoreta": a, f = arvoreta(q.get("alt", 2.7)*s, 1.0*s, r, int(1000*s), .17); C.add(a.mover(x, y, z), "tronco", e, e); C.add(f.mover(x, y, z), "folhagem_clara", e, e); C.colide(x-.18, y-.18, z, x+.18, y+.18, z+2)
    elif t == "arbusto": moita(C, x, y, z+.09*s, .36*s, e, e, 560, q.get("mat", "folha_escura"), .085, sd, .85, q.get("flor"), q.get("flores", 9 if q.get("flor") else 0), .045)
    elif t == "capim": C.add(touceira(56, .60*s, r).mover(x, y, z), "capim", e, e)
    elif t == "roseta": C.add(roseta(20, .9*s, .075, r, (30, 85), (18, 84), 5, .25).mover(x, y, z), q.get("mat", "folha_palma"), e, e)
    elif t == "folhagem": macico(C, [(q.get("nome", ("calathea_orbifolia_01_a", "fern_02_b", "anthurium_botany_01_c", "fern_02_c", "calathea_orbifolia_01_c", "fern_02_a")[sd % 6]), x, y, z, g, 1.15*s)])
    elif t == "pedra": C.add(suaviza_pedra(.15*s, r).mover(x, y, z+.02), "pedra_clara", e, e)
    elif t == "cerca":        # "de"/"ate": extremos; alinhada ao eixo x ou y
        (xa, ya), (xb, yb) = q["de"], q["ate"]; h, l = q.get("alt", .9), q.get("larg", .45); L = math.hypot(xb-xa, yb-ya); az = math.degrees(math.atan2(yb-ya, xb-xa)); zz = solo((xa+xb)/2, (ya+yb)/2); C.add(caixa(L-.1, l*.6, h-.12).graus(az).mover((xa+xb)/2, (ya+yb)/2, zz-.05), "folha_escura", e, e); C.add(cerca(-L/2, L/2, 0, 0, h, l, 130, r).graus(az).mover((xa+xb)/2, (ya+yb)/2, zz), "folhagem", e, e)
        n = max(1, int(L/.5)); [C.colide(min(p[0], u[0])-l*.35, min(p[1], u[1])-l*.35, zz-.5, max(p[0], u[0])+l*.35, max(p[1], u[1])+l*.35, zz+h) for i in range(n) for p, u in [((xa+(xb-xa)*i/n, ya+(yb-ya)*i/n), (xa+(xb-xa)*(i+1)/n, ya+(yb-ya)*(i+1)/n))]]
    elif t == "trepadeira":   # sobre um muro: "de"/"ate" e o lado para onde cresce (graus)
        (xa, ya), (xb, yb) = q["de"], q["ate"]; L = math.hypot(xb-xa, yb-ya); az = math.degrees(math.atan2(yb-ya, xb-xa))-90; zz = solo((xa+xb)/2, (ya+yb)/2); m = trepadeira([(0, 0, -.1, q.get("alt", 1.6)*.8), (0, L*.5, -.1, q.get("alt", 1.6)), (0, L, -.1, q.get("alt", 1.6)*.75)], .28, 150, r, .24); C.add(m.graus(az).mover(xa, ya, zz), "folhagem", e, e)
    elif t == "luz": espeto(C, x, y, z, tuple(q.get("para", (0, .4, 1))), q.get("pot", 10))
    else: raise K.Erro(f"planta desconhecida: {t}")

def automatico(r):
    """canteiros nas bordas dos jardins, longe de portas, janelas baixas e caminhos; uma arvoreta e luzes de piso"""
    from externos import REGIOES
    out = []; port = unary_union([Point(v.c).buffer(1.1) for v in VAOS if v.fora and v.tipo not in ("fixo", "janela", "basculante", "maximar")]+[r_["g"].buffer(.12) for r_ in REGIOES if r_["mat"] != "grama"]) if VAOS else box(0, 0, 0, 0)
    for q in REGIOES:
        if q["mat"] != "grama" or q["tipo"] != "jardim": continue
        for g in polys(q["g"]):
            if g.area < 1.5: continue
            livre = g.buffer(-.28).difference(port); borda = g.exterior.parallel_offset(.42, "left" if g.exterior.is_ccw else "right") if g.area > 6 else g.buffer(-.4).exterior if not g.buffer(-.4).is_empty and hasattr(g.buffer(-.4), "exterior") else None
            if borda is None or borda.is_empty: continue
            s = .3; i = 0; k = 0; passo = 1.0 if g.area < 60 else 1.35
            while s < borda.length and k < 70:
                p = borda.interpolate(s)
                if livre.contains(p):
                    t = ("arbusto", "capim", "folhagem", "arbusto", "roseta", "capim", "folhagem")[i % 7]; it = {"tipo": t, "em": [p.x+r.uniform(-.06, .06), p.y+r.uniform(-.06, .06)], "esc": r.uniform(.8, 1.1)}
                    if t == "arbusto" and i % 2: it["flor"] = ("flor_branca", "flor_rosa")[i // 7 % 2]
                    out.append(it); k += 1
                    if i % 6 == 3: out.append({"tipo": "luz", "em": [p.x+.25, p.y+.1], "pot": 8})
                s += passo*r.uniform(.75, 1.25); i += 1
            if g.area > 12:
                m = livre.buffer(-1.0); m = max(polys(m), key=lambda u: u.area) if polys(m) else None
                if m is not None: c = m.representative_point(); out.append({"tipo": "arvoreta", "em": [c.x, c.y], "esc": 1.05})
    return out

def arvores(C, r):
    """arvores do entorno: tres prototipos instanciados, longe do lote, dos vizinhos e da rua"""
    import externos as X
    n = K.ENT.get("arvores", {"urbano": 30, "campo": 46, "cidade": 26}.get(K.ENT["tipo"], 0))
    if not n: return
    for nome, (alt, copa, nc, tam, vt) in {"arvore_a": (7.2, 2.9, 1500, .74, .75), "arvore_b": (8.8, 2.3, 1400, .70, 1.15), "arvore_c": (5.0, 2.2, 1050, .58, .8)}.items():
        t, f = arvore(alt, copa, r, nc, tam, vt); C.prototipos[nome] = [("tronco", t), ("folhagem", f)]
    x0, y0, x1, y1 = K.CAIXA; fora = box(x0-5, y0-(1 if X.URB else 5), x1+5, y1+6); viz = [box(*v[:4]).buffer(2.6) for v in X.VIZINHAS]; rua = box(-999, X.YF-2*X.CAL-X.RUA-2.6, 999, X.YF+.5) if X.URB else box(0, 0, 0, 0); a, b, c, d = X.LIM; L = []; t = 0
    while len(L) < n and t < 4000:
        t += 1; x, y = r.uniform(a+3, c-3), r.uniform(b+3, d-3); p = Point(x, y)
        if fora.contains(p) or rua.contains(p) or any(v.contains(p) for v in viz) or any(math.dist((x, y), q[1][:2]) < 5.5 for q in L): continue
        L.append(("arvore_"+"abc"[r.integers(3)], (float(x), float(y), X.solo(x, y)-.1), float(r.uniform(.85, 1.25))))
    C.instancias = L

def tudo(C):
    r = np.random.default_rng(42); P = list(DEC.get("plantas", []))
    if DEC.get("jardim_automatico", True) and K.LOTE is not None and not K.APTO: P += automatico(np.random.default_rng(9))
    for i, q in enumerate(P):
        try: planta(C, q, r)
        except KeyError as e: raise K.Erro(f"plantas[{i}] ({q.get('tipo')}): falta {e}")
    arvores(C, r)

def suaviza_pedra(R, r):
    from geo import esfera
    m = esfera(R, 14, 9, .62); f = r.uniform(0, 6.28, 6); d = m.P/np.linalg.norm(m.P, axis=1, keepdims=True).clip(1e-6); k = 1+.13*np.sin(d[:, 0]*3+f[0])*np.cos(d[:, 1]*2.6+f[1])+.09*np.sin(d[:, 2]*4+d[:, 0]*2+f[2]); m.P = m.P*k[:, None]*np.array([1.25, .95, 1]); m.UV = m.P[:, :2]*1.0
    return suaviza(m)
