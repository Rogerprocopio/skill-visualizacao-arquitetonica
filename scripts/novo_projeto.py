#!/usr/bin/env python3
"""Cria a pasta de um projeto novo a partir do kit. So usa a biblioteca padrao do Python.
uso: python3 novo_projeto.py <pasta nova> [--cad desenho.dwg|.dxf] [--exemplo]
  --cad       copia o desenho para original/ (so leitura, com SHA-256) e converte para dados/desenho.dxf. O arquivo recebido nao e tocado.
  --exemplo   comeca com a Casa Exemplo (ficticia), para testar a instalacao ou ver como os dados sao escritos."""
import datetime, hashlib, os, shutil, subprocess, sys
S = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); KIT = os.path.join(S, "assets", "kit"); ar = sys.argv[1:]
cad = os.path.abspath(os.path.expanduser(ar[ar.index("--cad")+1])) if "--cad" in ar else None; livres = [a for i, a in enumerate(ar) if not a.startswith("--") and (i == 0 or ar[i-1] != "--cad")]
if len(livres) != 1: sys.exit(__doc__)
D = os.path.abspath(os.path.expanduser(livres[0]))
if os.path.exists(D) and os.listdir(D): sys.exit(f"{D} ja existe e nao esta vazia. Escolha outra pasta: este script nunca escreve por cima.")
if os.path.commonpath([D, S]) == S: sys.exit("crie o projeto fora da pasta da skill")
if cad and not os.path.isfile(cad): sys.exit(f"nao achei {cad}")
if cad and os.path.splitext(cad)[1].lower() not in (".dwg", ".dxf"): sys.exit("o desenho precisa ser .dwg ou .dxf")
shutil.copytree(KIT, D, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", ".DS_Store", "node_modules")); [os.makedirs(os.path.join(D, p), exist_ok=True) for p in ("original", "dados/img", "render-ia/imagens")]
if "--exemplo" in ar: [shutil.copyfile(os.path.join(S, "assets", "exemplo", f), os.path.join(D, "projeto", f)) for f in ("casa.json", "decoracao.json")]
print("projeto criado em", D)
if cad:
    h = hashlib.sha256(open(cad, "rb").read()).hexdigest(); e = os.path.splitext(cad)[1].lower(); o = os.path.join(D, "original", os.path.basename(cad)); shutil.copyfile(cad, o); os.chmod(o, 0o444)
    if hashlib.sha256(open(o, "rb").read()).hexdigest() != h: sys.exit("a copia do desenho saiu diferente do original")
    open(os.path.join(D, "original", "LEIA.txt"), "w", encoding="utf-8").write(f"{os.path.basename(cad)}\nrecebido em {datetime.date.today():%d/%m/%Y}\nSHA-256 {h}\nNunca edite este arquivo. As ferramentas leem dados/desenho.dxf, convertido a partir dele.\n"); print("original copiado, SHA-256", h[:16]+"…")
    dxf = os.path.join(D, "dados", "desenho.dxf")
    if e == ".dxf": shutil.copyfile(cad, dxf)
    else:
        x = shutil.which("dwg2dxf")
        if not x: sys.exit("falta converter o DWG: instale o LibreDWG (macOS: brew install libredwg; Linux: pacote libredwg-tools ou compile), ou peca o arquivo salvo em DXF pelo AutoCAD (SALVARCOMO > DXF).\nDepois: dwg2dxf -y -o dados/desenho.dxf \"original/<arquivo>.dwg\"")
        r = subprocess.run([x, "-y", "-o", dxf, o], capture_output=True, text=True, errors="replace")
        if not os.path.exists(dxf) or os.path.getsize(dxf) < 2000: sys.exit("a conversao falhou:\n"+r.stderr[-600:]+"\nPeca o arquivo em DXF, ou em DWG de versao 2010 a 2018.")
        n = sum("ERROR" in l for l in r.stderr.splitlines()); print(f"convertido: dados/desenho.dxf ({os.path.getsize(dxf)/1e6:.1f} MB{f', {n} avisos do conversor: confira se nada sumiu do desenho' if n else ''})")
