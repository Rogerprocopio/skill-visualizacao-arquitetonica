"""Monta e confere a pasta entrega/: modelo 3D pronto para abrir, imagens, descricao, narracao e o projeto web para publicar.
uso: python modelo/entrega.py [--rascunho]     sem --rascunho, pendencias impedem a entrega; com ele, a pasta sai com as pendencias listadas no LEIA-ME."""
import datetime, glob, json, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import casa as K, privacidade
from PIL import Image
R = K.RAIZ; W = os.path.join(R, "web"); EN = os.path.join(R, "entrega"); P = lambda *a: os.path.join(R, *a); le = lambda *a: json.load(open(P(*a), encoding="utf-8")) if os.path.exists(P(*a)) else {}; mt = lambda *a: os.path.getmtime(P(*a)) if os.path.exists(P(*a)) else 0
AP, NA, CF, LZ = le("projeto", "apresentacao.json"), le("web", "src", "narracao.json"), le("render-ia", "conferencia", "resultado.json"), le("modelo", "saida", "luz.json"); V = le("projeto", "vistas.json").get("vistas", []); F, I = [], []      # F = pendencias, I = observacoes
foto = lambda i: next((f for e in ("png", "jpg", "jpeg", "webp") for f in glob.glob(P("render-ia", "imagens", f"{i}.{e}"))), None)

# ---- o que falta
if not mt("web", "dist", "index.html"): sys.exit("falta o site: rode fluxo.py web")
if mt("web", "dist", "index.html") < max(mt("projeto", "apresentacao.json"), mt("web", "src", "narracao.json"), mt("modelo", "saida", "cena_bake.pkl")): F.append("o site é mais antigo que os dados (rode fluxo.py web)")
if mt("modelo", "saida", "cena_bake.pkl") < max(mt("projeto", "casa.json"), mt("projeto", "decoracao.json"), mt("projeto", "materiais.json"))-1: F.append("a luz foi calculada antes da última mudança do projeto (rode fluxo.py luz e web)")
if LZ.get("qualidade") != "final": F.append("iluminação em qualidade de rascunho (rode fluxo.py luz --qualidade final e web)")
if not K.confere_trava(): F.append("arquitetura ainda não aprovada, ou alterada depois da aprovação (modelo/trava.py)")
ok = [v for v in V if foto(v["id"]) and CF.get(v["id"], {}).get("decisao") == "aprovada"]; rec = [v["id"] for v in V if foto(v["id"]) and v not in ok]; sem = [v["id"] for v in V if not foto(v["id"])]
if not ok: F.append("nenhuma imagem fotorrealista aprovada em render-ia/imagens")
elif sem: I.append("vistas sem imagem fotorrealista: "+", ".join(sem))
if rec: I.append("imagens que ficaram de fora por não terem sido aprovadas na conferência: "+", ".join(rec))
if not NA.get("falas"): F.append("falta a narração (fluxo.py narra)")
elif NA.get("rascunho"): F.append("narração provisória, com a voz do macOS")
elif set(NA["falas"]) != {t["id"] for t in AP.get("tour", []) if t.get("fala")}: F.append("a narração não corresponde às falas atuais (rode fluxo.py narra e web)")
if not os.path.exists(P("docs", "descricao.md")) or mt("docs", "descricao.md") < mt("projeto", "apresentacao.json"): F.append("descrição desatualizada (fluxo.py descricao)")
if F and "--rascunho" not in sys.argv: print("PENDENCIAS:"); [print("  -", x) for x in F]; sys.exit("entrega nao montada. Resolva ou use --rascunho.")

# ---- monta
if os.path.exists(EN): shutil.rmtree(EN)
[os.makedirs(os.path.join(EN, d)) for d in ("imagens", "descricao")]; shutil.copytree(os.path.join(W, "dist"), os.path.join(EN, "modelo-3d")); ig = shutil.ignore_patterns("node_modules", "dist", "bruto", ".vercel", ".navegadores", "narracao", "ferramentas", "package-lock.json", "*.log", ".DS_Store"); shutil.copytree(W, os.path.join(EN, "projeto-web"), ignore=ig)
if os.path.exists(P("narracao")): shutil.copytree(P("narracao"), os.path.join(EN, "narracao"), ignore=shutil.ignore_patterns(".DS_Store"))
pk = le("web", "package.json"); fixa = lambda n, v: le("web", "node_modules", *n.split("/"), "package.json").get("version", v); pk["dependencies"] = {n: fixa(n, v) for n, v in pk["dependencies"].items()}; pk["devDependencies"] = {"vite": fixa("vite", pk["devDependencies"]["vite"])}; json.dump(pk, open(os.path.join(EN, "projeto-web", "package.json"), "w"), indent=1)      # versoes exatas, so o que o site usa
shutil.copyfile(os.path.join(W, "public", "vercel.json"), os.path.join(EN, "projeto-web", "vercel.json"))
for n, v in enumerate(ok, 1):      # regrava os pixels sem metadados (localizacao, conta, prompt)
    im = Image.open(foto(v["id"])).convert("RGB"); q = Image.new("RGB", im.size); q.paste(im); q.save(os.path.join(EN, "imagens", f"{n:02d}-{v['id'].replace('_', '-')}.jpg"), quality=94, subsampling=0)
md = open(P("docs", "descricao.md"), encoding="utf-8").read() if os.path.exists(P("docs", "descricao.md")) else ""; open(os.path.join(EN, "descricao", "descricao.md"), "w", encoding="utf-8").write(md); lim = lambda t: re.sub(r"\n{3,}", "\n\n", re.sub(r"(?m)^\|[-| ]+\|$\n?|^#+ ", "", t).replace("| ", "").replace(" |", " ·").replace("|", "")); open(os.path.join(EN, "descricao", "descricao.txt"), "w", encoding="utf-8").write(lim(md))
open(os.path.join(EN, "abrir.command"), "w").write('#!/bin/sh\n# Mac e Linux: abre o modelo 3D no navegador (feche esta janela para encerrar)\ncd "$(dirname "$0")/modelo-3d" && (sleep 1; open http://localhost:8123 2>/dev/null || xdg-open http://localhost:8123) & cd "$(dirname "$0")/modelo-3d" && python3 -m http.server 8123 --bind 127.0.0.1\n'); os.chmod(os.path.join(EN, "abrir.command"), 0o755)
open(os.path.join(EN, "abrir.bat"), "w", newline="\r\n").write('@echo off\nrem Windows: abre o modelo 3D no navegador (feche esta janela para encerrar)\ncd /d "%~dp0modelo-3d"\nstart "" http://localhost:8123\npy -m http.server 8123 --bind 127.0.0.1 || python -m http.server 8123 --bind 127.0.0.1\n')
A = le("web", "src", "apresentacao.json"); cred = [*A.get("creditos", []), *NA.get("creditos", [])]; tam = lambda d: sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(d) for f in fs)/1e6
open(os.path.join(EN, "projeto-web", "README.md"), "w", encoding="utf-8").write(f"""# {A['nome']}: visita 3D

Site estático (Vite + Three.js). Não precisa de servidor, banco de dados nem chave.

```bash
npm install
npm run dev        # abre em http://localhost:5173
npm run build      # gera dist/
```

**Publicar na Vercel:** importe esta pasta como projeto (ela reconhece o Vite; saída em `dist`) ou rode `npx vercel` aqui dentro. `vercel.json` já traz as regras de cache. Depois de saber o endereço, preencha `url` em `src/apresentacao.json` e gere de novo, para a miniatura do link funcionar em redes sociais e mensagens.

**Outros serviços:** envie o conteúdo de `dist/` para qualquer hospedagem de arquivos estáticos.

`src/apresentacao.json` tem os textos, `src/narracao.json` a lista de falas e `public/` o modelo, as texturas, a luz e os áudios.
""")
open(os.path.join(EN, "LEIA-ME.md"), "w", encoding="utf-8").write(f"""# {A['nome']}: pacote de apresentação

{A['resumo']}

| Pasta | O que é |
|---|---|
| `modelo-3d/` | Visita 3D pronta. Dê dois cliques em `abrir.command` (Mac) ou `abrir.bat` (Windows, com Python instalado). Abrir o `index.html` direto não funciona: os navegadores bloqueiam a leitura dos arquivos 3D fora de um servidor |
| `imagens/` | {len(ok)} imagens fotorrealistas, feitas por IA a partir de capturas do modelo 3D |
| `descricao/` | Descrição do imóvel, em Markdown e texto simples |
| `narracao/` | Narração completa, falas separadas, roteiro e legenda com tempos |
| `projeto-web/` | Código e arquivos da visita, prontos para publicar (veja o README de lá) |

## O que é do projeto e o que é proposta

{A['nota']} As imagens de IA são ilustrativas: servem para vender a ideia, não para medir nem para obra.

"""+("## Pendências desta versão\n\n"+"\n".join(f"- {x[0].upper()+x[1:]}" for x in F)+"\n\n" if F else "")+("## Observações\n\n"+"\n".join(f"- {x[0].upper()+x[1:]}" for x in I)+"\n\n" if I else "")+f"""## Créditos e licenças

{chr(10).join('- '+c for c in cred)}
"""+("- O plano gratuito do ElevenLabs não permite uso comercial e exige o crédito acima. Para anunciar o imóvel, gere a narração de novo em um plano pago.\n" if NA.get("credito_no_titulo") else ""))
# ---- confere
Z = privacidade.pasta(EN); dist = tam(os.path.join(EN, "modelo-3d")); mai = max((os.path.getsize(f), f) for f in glob.glob(os.path.join(EN, "modelo-3d", "**"), recursive=True) if os.path.isfile(f)); ref = set()
for f in glob.glob(os.path.join(EN, "modelo-3d", "assets", "*.js")): ref |= set(re.findall(r'"a":"([\w.-]+\.(?:mp3|wav|m4a))"', open(f, encoding="utf-8").read()))
falta = [x["a"] for x in NA.get("falas", {}).values() if not os.path.exists(os.path.join(EN, "modelo-3d", "voz", x["a"]))]+[f for f in ("index.html", "capa.jpg", "dados/cena.json", "dados/malhas.bin", "vercel.json") if not os.path.exists(os.path.join(EN, "modelo-3d", f))]
if falta: F.append("arquivos ausentes no modelo 3D: "+", ".join(falta))
json.dump(dict(nome=A["nome"], data=datetime.date.today().isoformat(), rascunho=bool(F), pendencias=F, observacoes=I, tamanhos_mb={d: round(tam(os.path.join(EN, d)), 1) for d in sorted(os.listdir(EN)) if os.path.isdir(os.path.join(EN, d))}, imagens=[v["id"] for v in ok], falas=len(NA.get("falas", {})), creditos=cred), open(os.path.join(EN, "manifesto.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for f, k, v in Z[:20]: print(f"  DADO PESSOAL {k}: {v[:3]}… em entrega/{f}")
print(f"entrega/ com {tam(EN):.0f} MB; modelo 3D {dist:.0f} MB, maior arquivo {mai[0]/1e6:.1f} MB; {len(ok)} imagens; {len(NA.get('falas', {}))} falas"); [print("  pendencia:", x) for x in F]; [print("  obs.:", x) for x in I]
if not privacidade.termos(): print("  obs.: dados/privado.txt nao existe; nomes e enderecos do carimbo nao foram procurados")
if dist > 95: print("  aviso: acima do limite de 100 MB por publicacao do plano gratuito da Vercel")
if Z: shutil.rmtree(EN); sys.exit("ENTREGA DESFEITA: ha dados pessoais. Remova na origem e monte de novo.")
if falta: sys.exit(1)
