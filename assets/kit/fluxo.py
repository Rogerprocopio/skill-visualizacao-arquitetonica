"""Conduz as etapas do projeto, na ordem certa e com as opcoes certas. Rode sempre com o Python do projeto:
    .venv/bin/python fluxo.py <etapa> [opcoes]

  sobrepoe            prova de fidelidade: modelo em cima do desenho original, parede por parede (dados/img/sobrepoe_*.png)
  valida              confere projeto/*.json: areas, vaos, moveis, trava da arquitetura, dados pessoais
  modelo              monta a cena 3D e refaz as texturas cuja cor mudou (segundos)
  sugere              primeira decoracao automatica (so se ainda nao houver moveis)
  vistas              escolhe os pontos de vista das imagens
  previa              imagens rapidas de conferencia de cada vista
  circulacao          confere se da para chegar a pe em todos os ambientes (segundos, antes de assar a luz)
  capturas            imagens de referencia para a IA (render-ia/capturas)
  pedidos             prompts por vista, neutros de provedor (render-ia/pedidos.json)
  confere             compara as imagens de IA com o projeto (render-ia/conferencia)   [--aprova ids | --recusa ids]
  refina              propoe cores a partir das imagens aprovadas   [--aplica todos | --aplica m1,m2]
  luz                 assa a iluminacao: --qualidade rascunho | final   [--modos dia,tarde,art]
  web                 exporta, comprime e gera o site (web/dist)
  descricao           fatos do imovel e rascunho dos textos (projeto/apresentacao.json, docs/descricao.md)
  narra               narracao: --provedor say | elevenlabs | composio | arquivos
  capa                foto de abertura do site        fotos <pasta> [nomes]: fotografa o site
  testa               abre o site num navegador real e confere cada ambiente   [--movel] [--tour: assiste ao tour inteiro]
  visao               confere que o recorte do que cada ambiente enxerga nao esconde nada
  entrega             monta e confere a pasta entrega/   [--rascunho: mesmo com pendencias]
  estado              mostra o que ja foi feito e o que esta desatualizado
  catalogo            lista os moveis com medidas e opcoes        trava [--congela | --autoriza "motivo"]"""
import json, os, shutil, subprocess, sys, time
R = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable; SA = os.path.join(R, "modelo", "saida"); WEB = os.path.join(R, "web"); ar = sys.argv[1:]
op = lambda n, d=None: ar[ar.index(n)+1] if n in ar and ar.index(n)+1 < len(ar) else d
RUIDO = ("Saved:", "Blender ", "Fra:", "Read ", "Time:", "| bake", "| render", "Baking map", "Info:", "color management")

def roda(cmd, filtra=True, cwd=R, **amb):
    """executa mostrando so as linhas uteis; para tudo no primeiro erro"""
    t = time.time(); p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", env={**os.environ, **{k: str(v) for k, v in amb.items()}}); fim = []
    for l in p.stdout:
        l = l.rstrip(); some = filtra and any(k in l for k in RUIDO); fim += [l] if some else []
        if l.strip() and not some: print("  "+l, flush=True)
    if p.wait(): print("\n".join(fim[-12:])); sys.exit(f"PAROU em: {' '.join(map(str, cmd[1:4]))} (codigo {p.returncode})")
    return time.time()-t
mod = lambda n, *a, **k: roda([PY, os.path.join("modelo", n+".py"), *a], **k)
def mt(*c): p = os.path.join(R, *c); return os.path.getmtime(p) if os.path.exists(p) else 0

QUAL = {   # lado do atlas e amostras por texel/vertice em cada conjunto de luz; a luz artificial precisa de mais amostras porque vem de muitas luminarias pequenas
    "rascunho": dict(L=1024, dia=dict(A0=24, A1=24, A2=12, A3=12, A4=16, V=12, I=6), tarde=dict(A0=24, A1=24, A2=12, A3=12, A4=16, V=12, I=6), art=dict(A0=32, A1=32, A2=24, A3=16, A4=16, V=16, I=8)),
    "final": dict(L=2048, dia=dict(A0=192, A1=192, A2=96, A3=96, A4=96, V=96, I=48), tarde=dict(A0=192, A1=192, A2=96, A3=96, A4=96, V=96, I=48), art=dict(A0=160, A1=160, A2=200, A3=128, A4=64, V=96, I=64))}
def luz():
    q = QUAL[op("--qualidade", "rascunho")]; L = q["L"]; modos = op("--modos", "dia,tarde,art").split(","); t0 = time.time(); bk = os.path.join(SA, "bake")
    if set(modos) == {"dia", "tarde", "art"} and "--continua" not in ar: mod("construir", ATLAS=L); shutil.copyfile(os.path.join(SA, "cena.pkl"), os.path.join(SA, "cena_bake.pkl")); shutil.rmtree(bk, ignore_errors=True)
    for m in modos:                 # cada alvo vira um arquivo: se a energia cair, --continua retoma do que falta
        falta = [f"{m}:{a}:{n}" for a, n in q[m].items() if "--continua" not in ar or not os.path.exists(os.path.join(bk, f"{m}_{a}.np{'z' if a == 'I' else 'y'}"))]
        if falta: mod("assar", *falta, ATLAS=L)
    mod("limpa"); json.dump(dict(qualidade=op("--qualidade", "rascunho"), segundos=round(time.time()-t0)), open(os.path.join(SA, "luz.json"), "w")); print(f"luz pronta em {(time.time()-t0)/60:.1f} min")

def modelo():
    mod("construir")
    if mt("projeto", "materiais.json") > mt("modelo", "saida", "tex_cores.json") or mt("modelo", "materiais.json") > mt("modelo", "saida", "tex_cores.json"): mod("texturas", "--atualiza")

def web():
    pub = os.path.join(WEB, "public"); node = shutil.which("node") or sys.exit("falta o Node.js")
    mod("exportar"); roda([node, "ferramentas/caminha.mjs"], cwd=WEB); mod("visivel", *([] if op("--qualidade") == "final" or (os.path.exists(os.path.join(SA, "luz.json")) and json.load(open(os.path.join(SA, "luz.json")))["qualidade"] == "final") else ["50", "2500"])); mod("exportar")
    roda([node, "ferramentas/empacota.mjs"], cwd=WEB); mod("comprime", "tex")
    if not os.path.exists(os.path.join(pub, "lm", "ceu_dia.ktx2")): mod("comprime", "ceu")
    if mt("modelo", "saida", "luz.json") > mt("web", "public", "lm", "dia_A0.ktx2"): [os.remove(os.path.join(pub, "lm", f)) for f in os.listdir(os.path.join(pub, "lm")) if not f.startswith("ceu_")]; mod("comprime", "lm")
    if not os.path.exists(os.path.join(pub, "capa.jpg")): sem = True; import cv2, numpy as np; cv2.imwrite(os.path.join(pub, "capa.jpg"), np.full((1080, 1920, 3), (52, 46, 42), np.uint8))
    else: sem = False
    roda(["npm", "run", "build", "--silent"], cwd=WEB)
    if sem: no_site(["ferramentas/capa.mjs"])

def servidor(pasta="dist"):
    """serve web/dist (ou outra pasta) num endereco local livre; devolve (processo, url)"""
    import re, socket
    s = socket.socket(); s.bind(("127.0.0.1", 0)); porta = s.getsockname()[1]; s.close(); p = subprocess.Popen([PY, "-m", "http.server", str(porta), "--bind", "127.0.0.1", "--directory", os.path.join(WEB, pasta)], cwd=WEB, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    for _ in range(60):
        try: socket.create_connection(("127.0.0.1", porta), .5).close(); break
        except OSError: time.sleep(.25)
    return p, f"http://127.0.0.1:{porta}/"
def no_site(*cmds, pasta="dist"):
    import signal
    p, u = servidor(pasta)
    try: [roda(["node", *c], filtra=False, cwd=WEB, URL_BASE=u) for c in cmds]
    finally: os.killpg(p.pid, signal.SIGTERM)

def estado():
    f = lambda t: time.strftime("%d/%m %H:%M", time.localtime(t)) if t else "-"; j = max(mt("projeto", "casa.json"), mt("projeto", "decoracao.json")); c = mt("modelo", "saida", "cena.pkl"); b = mt("modelo", "saida", "cena_bake.pkl"); d = mt("web", "dist", "index.html"); q = json.load(open(os.path.join(SA, "luz.json")))["qualidade"] if mt("modelo", "saida", "luz.json") else "-"
    n = lambda *p: len([x for x in os.listdir(os.path.join(R, *p)) if x.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".mp3"))]) if os.path.isdir(os.path.join(R, *p)) else 0
    print(f"""dados do projeto   {f(j)}   arquitetura {'travada' if mt('projeto', '.arquitetura.lock') else 'ainda NAO aprovada/travada'}
cena 3D            {f(c)}   {'ainda nao montada' if not c else 'DESATUALIZADA: rode modelo' if c < j else 'em dia'}
capturas           {n('render-ia', 'capturas')} imagens    imagens de IA: {n('render-ia', 'imagens')}
luz                {f(b)}   qualidade {q}   {'ainda nao calculada' if not b else 'DESATUALIZADA: rode luz' if b < c-1 else 'em dia'}
site (web/dist)    {f(d)}   {'ainda nao gerado' if not d else 'DESATUALIZADO: rode web' if d < max(b, mt('projeto', 'apresentacao.json')) else 'em dia'}
narracao           {n('web', 'public', 'voz')} falas
entrega            {f(mt('entrega', 'manifesto.json'))}""")

ET = dict(sobrepoe=lambda: roda([PY, "ferramentas/sobrepoe.py", *ar[1:]]), valida=lambda: mod("valida", *ar[1:]), modelo=modelo, refina=lambda: mod("refina", *ar[1:]), catalogo=lambda: mod("moveis"), trava=lambda: mod("trava", *ar[1:]), sugere=lambda: mod("sugere", *ar[1:]), vistas=lambda: mod("vistas", *ar[1:]), previa=lambda: mod("capturas", "--rapido", "--folha", *ar[1:]), capturas=lambda: mod("capturas", *ar[1:]), pedidos=lambda: mod("pedidos", *ar[1:]), confere=lambda: mod("confere", *ar[1:]), luz=luz, web=web, circulacao=lambda: (mod("exportar", "--sem-luz"), roda(["node", "ferramentas/caminha.mjs"], cwd=WEB)),
    descricao=lambda: mod("descreve", *ar[1:]), narra=lambda: roda(["node", "ferramentas/narra.mjs", *ar[1:]], filtra=False, cwd=WEB), testa=lambda: no_site(["ferramentas/testa.mjs", *ar[1:]]), capa=lambda: no_site(["ferramentas/capa.mjs", *ar[1:]]), visao=lambda: no_site(["ferramentas/visao.mjs", *ar[1:]]), fotos=lambda: no_site(["ferramentas/fotos.mjs", *ar[1:]]), entrega=lambda: (mod("entrega", *ar[1:]), no_site(["ferramentas/testa.mjs", "--rapido"], pasta=os.path.join("..", "entrega", "modelo-3d"))), estado=estado)
if __name__ == "__main__":
    if not ar or ar[0] not in ET: sys.exit(__doc__)
    ET[ar[0]]()
