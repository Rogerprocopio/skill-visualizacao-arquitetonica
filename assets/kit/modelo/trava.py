"""Trava da arquitetura. Depois que a modelagem (etapa 2) e conferida, casa.json fica congelado: o refinamento visual (etapa 4) so mexe na decoracao.
uso: trava.py --congela | --autoriza "motivo dado pela pessoa dona do projeto" | (sem argumentos: situacao)"""
import datetime, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import casa as K
h = K.assinatura(); f = K.TRAVA; d = json.load(open(f)) if os.path.exists(f) else None; hoje = datetime.date.today().isoformat()
if "--congela" in sys.argv:
    if d and d["hash"] != h: sys.exit("ja existe uma trava com outra arquitetura; use --autoriza \"motivo\"")
    d = d or dict(hash=h, desde=hoje, historico=[])
elif "--autoriza" in sys.argv:
    m = " ".join(sys.argv[sys.argv.index("--autoriza")+1:]).strip()
    if not m: sys.exit("diga o motivo e quem autorizou")
    d = d or dict(historico=[]); d["historico"].append(dict(data=hoje, de=d.get("hash"), para=h, motivo=m)); d.update(hash=h, desde=hoje)
else: sys.exit("sem trava" if not d else f"arquitetura {'IGUAL a aprovada' if d['hash'] == h else 'DIFERENTE da aprovada'} (desde {d['desde']})")
json.dump(d, open(f, "w"), ensure_ascii=False, indent=1); print("arquitetura congelada:", h)
