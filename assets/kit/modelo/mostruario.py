"""Folha de amostras do catalogo de moveis: modelo/saida/mostruario.jpg. uso: python modelo/mostruario.py [peca ...] [amostras=12]"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import catalogo, construir
from geo import Cena, caixa, cx
import cena_blender as CB

am = next((int(a[9:]) for a in sys.argv[1:] if a.startswith("amostras=")), 12); q = [a for a in sys.argv[1:] if "=" not in a] or list(catalogo.CAT)
C = Cena(); x = y = 0.0; alto = 0; pos = []; largura = 24 if len(q) > 12 else 12
for n in q:
    c = catalogo.CAT[n]; L, P, H = c["L"], c["P"], c["H"]; T = Cena(); T.prototipos = C.prototipos; teto = c["op"].get("teto")
    try: c["f"](T, L, P, H)
    except Exception as e: print("FALHOU", n, type(e).__name__, e); raise
    w = max(L, .5)+.7
    if x+w > largura: x = 0; y -= 3.4
    for g in T.regs: g.atlas = "A4"
    C.insere(T, x+w/2, y, 2.4 if teto else 0, 180, "ext", "ext"); pos.append((n, x+w/2, y-P)); x += w
C.add(cx(-1, y-4, -.1, largura+1, 2, 0, sub=2), "porcelanato", "ext", "ext"); C.portas = {}
M = construir.finaliza(C); usados = {m["mat"] for m in M if not m["mat"].startswith("ph:")}; print("materiais sem definicao:", sorted(usados-set(CB.MAT)) or "nenhum")
CB.limpa(); D = dict(malhas=M, luzes=[], instancias=[], prototipos={}, portais=[]); CB.objetos(D); CB.mundo("dia", D); m = (y-2.0)/2; W = 1800; esc = largura+1; inc = math.radians(48); alt = (2-y+2)*math.sin(inc)+2.6
CB.camera((largura/2, m-30*math.cos(inc), 30*math.sin(inc)+.6), (largura/2, m, .6), 40, W, int(W*alt/esc), orto=esc); arq = os.path.join(CB.SAIDA, "mostruario.png"); CB.render(arq, am)
from PIL import Image, ImageDraw
im = Image.open(arq).convert("RGB"); d = ImageDraw.Draw(im); k = W/esc
for n, a, b in pos: d.text((im.width/2+(a-largura/2)*k-3*len(n), im.height/2-((b-m)*math.sin(inc)-.6*math.cos(inc))*k+6), n, fill=(20, 20, 20))
im.save(arq[:-4]+".jpg", quality=88); print(arq[:-4]+".jpg")
