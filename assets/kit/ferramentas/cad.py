"""Le o desenho (DXF) e guarda em cache o que as outras ferramentas usam: segmentos, arcos e textos, com blocos explodidos."""
import os, pickle, sys
import numpy as np
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DADOS = os.path.join(RAIZ, "dados"); IMG = os.path.join(DADOS, "img")
PULA = ("HATCH", "POINT", "OLE2FRAME", "VIEWPORT", "WIPEOUT", "IMAGE", "ACAD_PROXY_ENTITY")
def abre(src):
    import ezdxf
    from ezdxf import recover
    try: return ezdxf.readfile(src)
    except Exception as e: print("leitura normal falhou, recuperando:", str(e)[:120]); doc, aud = recover.readfile(src); print(f"  {len(aud.errors)} erros, {len(aud.fixes)} corrigidos"); return doc
def desenho(src=None):
    src = src or os.path.join(DADOS, "desenho.dxf"); c = os.path.splitext(src)[0]+".pkl"
    if not os.path.exists(src): sys.exit(f"nao achei {src}")
    if os.path.exists(c) and os.path.getmtime(c) > os.path.getmtime(src): return pickle.load(open(c, "rb"))
    from ezdxf import disassemble, path
    doc = abre(src); S, A, T, ruim, cont = [], [], [], 0, {}
    for top in doc.modelspace():
        bl = top.dxf.name if top.dxftype() == "INSERT" else None; cont[(top.dxf.layer, top.dxftype())] = cont.get((top.dxf.layer, top.dxftype()), 0)+1
        for e in disassemble.recursive_decompose([top]):
            t = e.dxftype(); la = e.dxf.layer if e.dxf.layer != "0" else top.dxf.layer      # layer 0 dentro de bloco herda a do bloco
            try:
                if t in ("TEXT", "MTEXT", "ATTRIB", "ATTDEF"):
                    s = e.plain_text() if t != "ATTRIB" else e.dxf.text; p = e.dxf.align_point if t == "TEXT" and (e.dxf.halign or e.dxf.valign) and e.dxf.hasattr("align_point") else e.dxf.insert; T.append((float(p[0]), float(p[1]), float(e.dxf.char_height if t == "MTEXT" else e.dxf.height), float(e.dxf.get("rotation", 0)), " ".join(s.split()), la, top.dxftype())); continue
                if t in PULA: continue
                if t == "ARC": ce = e.ocs().to_wcs(e.dxf.center); A.append((float(ce[0]), float(ce[1]), float(e.dxf.radius), float(e.dxf.start_angle), float(e.dxf.end_angle), la, bl))
                q = np.array([(v.x, v.y) for v in path.make_path(e).flattening(2, segments=8)])
                if len(q) > 1: S.append((q, la, top.dxftype(), t, bl))
            except Exception: ruim += 1
    D = dict(segs=S, arcos=A, textos=T, versao=doc.dxfversion, insunits=doc.header.get("$INSUNITS", 0), cont=cont, blocos=sorted({x[4] for x in S if x[4]}), layouts=[l.name for l in doc.layouts], falhas=ruim); pickle.dump(D, open(c, "wb")); return D
def escala(D):
    """unidades por metro, pela folha das portas (arcos de ~90 graus com raio entre 0,55 e 1,30 m); so depois olha o cabecalho, que costuma estar errado"""
    r = np.array([a[2] for a in D["arcos"] if 75 < (a[4]-a[3]) % 360 < 105]); n = {k: int(((r > .55*k) & (r < 1.3*k)).sum()) for k in (1, 100, 1000)}; k = max(n, key=n.get)
    return (k, f"{n[k]} arcos de porta") if n[k] >= 2 else ({4: 1000, 5: 100, 6: 1}.get(D["insunits"], 1), "cabecalho do arquivo (nao achei portas; confirme com uma cota)")
