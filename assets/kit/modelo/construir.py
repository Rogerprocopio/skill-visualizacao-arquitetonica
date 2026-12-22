"""Monta a cena completa e grava modelo/saida/cena.pkl (malhas prontas para bake e exportacao)."""
import json, os, pickle, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from geo import Cena, monta_atlas, junta, orienta
import casa as K

AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(AQUI, "saida")

def monta(so_arq=False):
    import arquitetura, externos
    C = Cena(); arquitetura.tudo(C); externos.tudo(C)
    if not so_arq:
        import moveis, paisagismo
        moveis.tudo(C); paisagismo.tudo(C)
    esp = os.path.join(K.PROJ, "especial.py")          # pecas sob medida deste projeto (opcional): def monta(C)
    if os.path.exists(esp):
        import importlib.util
        s = importlib.util.spec_from_file_location("especial", esp); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); m.monta(C)
    return C

LADO = {a: int(os.environ.get("ATLAS", 2048)) for a in ("A0", "A1", "A2", "A3", "A4")}
def finaliza(C):
    """Agrupa por (camada, zona, material) e gera UV de lightmap."""
    malhas = []
    for at in ("A0", "A1", "A2", "A3", "A4", "X"):
        rs = [r for r in C.regs if (r.atlas or "A2") == at]
        if not rs: continue
        t = time.time()
        d, itens = monta_atlas(rs, LADO.get(at, 64) if at != "X" else 512, dmax=(110 if at != "X" else 4))
        print(f"  {at}: {len(rs)} regioes, {d:.1f} texel/m, {time.time()-t:.1f}s")
        g = {}
        for r, P, N, tx, uv1, T in itens:
            g.setdefault((r.camada, r.zona, r.mat), []).append((P, N, tx, uv1, T))
        for (cam, zn, mt), L in g.items():
            off, Ts = 0, []
            for x in L: Ts.append(x[4] + off); off += len(x[0])
            malhas.append(dict(nome=f"{at}|{cam}|{zn}|{mt}", tipo="L" if at != "X" else "X", atlas=at, camada=cam, zona=zn, mat=mt,
                P=np.concatenate([x[0] for x in L]), N=np.concatenate([x[1] for x in L]), UV=np.concatenate([x[2] for x in L]),
                UV1=np.concatenate([x[3] for x in L]), T=np.concatenate(Ts)))
    g = {}
    for m, mt, zn, cam, tp in C.livres:
        g.setdefault((tp, cam, zn, mt), []).append(m)
    for (tp, cam, zn, mt), L in g.items():
        m = junta(L)
        if tp[0] == "V" and not mt.startswith("ph:"): m = orienta(m)
        malhas.append(dict(nome=f"{tp}|{cam}|{zn}|{mt}", tipo=tp[0], anim=tp[2:] or None, atlas=None, camada=cam, zona=zn, mat=mt, P=m.P, N=m.N, UV=m.UV, UV1=None, T=m.T))
    return malhas

if __name__ == "__main__":
    os.makedirs(SAIDA, exist_ok=True)
    if K.confere_trava() is False:
        sys.exit("PARADO: projeto/casa.json mudou depois de a arquitetura ter sido aprovada.\nSe foi sem querer, desfaca. Se a pessoa dona do projeto autorizou, registre: python modelo/trava.py --autoriza \"motivo\"")
    try: t = time.time(); C = monta("--arq" in sys.argv)
    except K.Erro as e: sys.exit(f"ERRO no projeto: {e}")
    print(f"geometria {time.time()-t:.1f}s; {len(C.regs)} regioes, {len(C.livres)} malhas livres, {len(C.luzes)} luzes")
    M = finaliza(C)
    pickle.dump(dict(malhas=M, luzes=C.luzes, colisores=C.colisores, pontos=C.pontos, instancias=C.instancias, prototipos=C.prototipos, portais=C.portais, portas=C.portas, sol=K.SOL), open(os.path.join(SAIDA, "cena.pkl"), "wb"))
    for tp in "LVGDEXA":
        L = [m for m in M if m["tipo"] == tp]
        print(tp, len(L), "malhas", sum(len(m["P"]) for m in L), "vert", sum(len(m["T"]) for m in L), "tri")
    print(f"total {time.time()-t:.1f}s")
