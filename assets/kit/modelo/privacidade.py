"""Procura dados pessoais em textos, nomes de arquivo e metadados. Usado por valida.py e entrega.py. uso: python modelo/privacidade.py <pasta ou arquivo>...
dados/privado.txt (nunca publicado): um termo por linha, com o que o carimbo do desenho traz (nomes, endereco, documentos). ferramentas/inventario.py sugere a lista."""
import os, re, sys, unicodedata, zipfile
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); LISTA = os.path.join(RAIZ, "dados", "privado.txt")
PAD = {"CPF": r"(?<![\d.])\d{3}\.\d{3}\.\d{3}-\d{2}(?!\d)", "CNPJ": r"(?<!\d)\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}(?!\d)", "e-mail": r"[A-Za-z0-9_.+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}(?:\.[A-Za-z]{2,})?", "telefone": r"(?<![\d.,-])\(?\d{2}\)?[ -]?9?\d{4}-\d{4}(?![\d-])", "registro profissional": r"\b(?:CREA|CAU|CFT|ART|RRT)\b[ /:-]*(?:[A-Z]{2}[ /:-]*)?(?:n[º°o.]*\s*)?[A-Z]?\d[\d.-]{3,}", "CEP": r"(?<![\d.])\d{5}-\d{3}(?!\d)"}
RX = {k: re.compile(v) for k, v in PAD.items()}; TEXTO = (".json", ".md", ".txt", ".html", ".js", ".mjs", ".css", ".py", ".svg", ".csv", ".xml", ".sh", ".yaml", ".yml"); PROIBIDO = (".dwg", ".dxf", ".dwl", ".dwl2", ".bak", ".rvt", ".sv$", ".pln", ".skp", ".env")
liso = lambda t: unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
def termos(): return [t.strip() for t in open(LISTA, encoding="utf-8") if len(t.strip()) > 2 and not t.startswith("#")] if os.path.exists(LISTA) else []
def examina(t, T=()):
    out = [(k, m.group(0)) for k, r in RX.items() for m in r.finditer(t)]; s = liso(t); return out+[("termo privado", x) for x in T if re.search(r"(?<![a-z0-9])"+re.escape(liso(x))+r"(?![a-z0-9])", s)]
def arquivo(f, T=()):
    n = os.path.basename(f); e = os.path.splitext(n)[1].lower(); out = [("arquivo de projeto CAD ou segredo", n)] if e in PROIBIDO or n.startswith(".env") else []; out += [(k+" no nome", v) for k, v in examina(n, T) if k == "termo privado"]
    if e in TEXTO and os.path.getsize(f) < 8e6: out += examina(open(f, encoding="utf-8", errors="ignore").read(), T)
    elif e in (".jpg", ".jpeg", ".png", ".webp", ".mp3", ".wav", ".m4a"):
        b = open(f, "rb").read(); b = b[:200000]+b[-20000:]; meta = " ".join(m.decode("latin1") for m in re.findall(rb"[\x20-\x7e\xa0-\xff]{6,}", b)) if b"Exif" in b or b"GPS" in b or b"<x:xmpmeta" in b or b[:3] == b"ID3" else ""; out += [x for x in examina(meta, T) if x[0] in ("e-mail", "termo privado", "CPF")]
        if b"GPSLatitude" in b or b"GPS\x00" in b: out.append(("localizacao GPS na foto", n))
    elif e == ".zip": out += [("arquivo CAD dentro do zip", i) for i in zipfile.ZipFile(f).namelist() if i.lower().endswith(PROIBIDO)]
    return out
def pasta(d, T=None, pula=("node_modules", ".git", "__pycache__")):
    T = termos() if T is None else T; out = []
    for r, ds, fs in os.walk(d):
        ds[:] = [x for x in ds if x not in pula]
        for f in fs: out += [(os.path.relpath(os.path.join(r, f), d), k, v) for k, v in arquivo(os.path.join(r, f), T)]
    return out
if __name__ == "__main__":
    A = [x for q in sys.argv[1:] for x in (pasta(q) if os.path.isdir(q) else [(q, *y) for y in arquivo(q, termos())])]
    for f, k, v in A: print(f"  {k}: {v[:3]}…  em {f}")          # nao repete o dado inteiro na tela nem em registros
    print(len(A), "ocorrencia(s)", "" if termos() else "| dados/privado.txt vazio: nomes e enderecos nao foram procurados"); sys.exit(1 if A else 0)
