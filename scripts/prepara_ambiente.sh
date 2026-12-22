#!/bin/bash
# Instala o que o projeto usa DENTRO da pasta dele. Pode rodar de novo: so faz o que falta.
# uso: prepara_ambiente.sh <pasta do projeto> [--reaproveita <outro projeto ja preparado>] [--so python,web,basisu,acervo,texturas] [--confere]
# Precisa de: uv, Node 20+, git, curl. Baixa ~1 GB (Blender 370 MB, acervo 450 MB); ocupa ~1,7 GB.
set -euo pipefail
[ $# -ge 1 ] || { sed -n 2,4p "$0"; exit 1; }
P=$(cd "$1" && pwd); shift; DE=""; SO="python,web,basisu,acervo,texturas"; CONF=""
while [ $# -gt 0 ]; do case "$1" in --reaproveita) DE=$(cd "$2" && pwd); shift 2;; --so) SO="$2"; shift 2;; --confere) CONF=1; shift;; *) echo "opcao desconhecida: $1"; exit 1;; esac; done
[ -f "$P/fluxo.py" ] || { echo "$P nao parece um projeto (falta fluxo.py)"; exit 1; }
cd "$P"; PY="$P/.venv/bin/python"; quer() { case ",$SO," in *",$1,"*) return 0;; *) return 1;; esac; }
diz() { printf '%s\n' "$*"; }
clona() { [ -n "$DE" ] && [ -e "$DE/$1" ] && [ ! -e "$P/$1" ] || return 1; mkdir -p "$(dirname "$P/$1")"; cp -cR "$DE/$1" "$P/$1" 2>/dev/null || cp -R "$DE/$1" "$P/$1"; diz "reaproveitado: $1"; }   # no macOS, cp -c nao ocupa espaco novo

estado() {
  ok() { [ "$1" = 0 ] && diz "ok     $2" || { diz "FALTA  $2"; F=1; }; }; F=0
  { [ -x "$PY" ] && "$PY" -c "import ezdxf,numpy,shapely,cv2,PIL,matplotlib" 2>/dev/null; } && r=0 || r=1; ok $r "Python e bibliotecas"
  { [ -x "$PY" ] && "$PY" -c "import bpy" >/dev/null 2>&1; } && r=0 || r=1; ok $r "Blender (bpy)"
  [ -d web/node_modules/three ] && r=0 || r=1; ok $r "bibliotecas do site"
  (cd web && node -e "import('playwright').then(p=>process.exit(require('fs').existsSync(p.chromium.executablePath())?0:1)).catch(()=>process.exit(1))" 2>/dev/null) && r=0 || r=1; ok $r "navegador de teste (Chromium)"
  { [ -x ferramentas/bin/basisu ] && ferramentas/bin/basisu -version >/dev/null 2>&1; } && r=0 || r=1; ok $r "compressor de texturas (basisu)"
  [ -s modelo/acervo/cache.pkl ] && r=0 || r=1; ok $r "acervo de texturas, moveis e plantas"
  [ "$(ls modelo/saida/tex 2>/dev/null | wc -l)" -gt 50 ] && r=0 || r=1; ok $r "texturas geradas"
  command -v dwg2dxf >/dev/null && r=0 || r=1; [ $r = 0 ] && diz "ok     conversor de DWG (dwg2dxf)" || diz "aviso  sem dwg2dxf: so abre DXF. Instalar mexe no sistema (macOS: brew install libredwg): peca autorizacao antes"
  return $F; }
[ -z "$CONF" ] || { estado; exit $?; }
for c in uv node npm git curl; do command -v $c >/dev/null || { diz "falta o programa: $c (uv: https://docs.astral.sh/uv; node: https://nodejs.org)"; exit 1; }; done

if quer python; then
  clona .venv || true
  [ -x "$PY" ] || uv venv --quiet --python 3.13 .venv
  "$PY" -c "import ezdxf,numpy,shapely,cv2,PIL,matplotlib" 2>/dev/null || uv pip install --quiet --python "$PY" -r ferramentas/requisitos.txt
  if ! "$PY" -c "import bpy" >/dev/null 2>&1; then
    case "$(uname -s)-$(uname -m)" in Darwin-arm64) A=macosx_13_0_arm64;; Linux-x86_64) A=manylinux_2_28_x86_64;; MINGW*|MSYS*) A=win_amd64;; *) diz "o Blender como biblioteca nao existe para $(uname -s) $(uname -m)"; exit 1;; esac
    diz "baixando o Blender (~370 MB)"; uv pip install --quiet --python "$PY" "https://download.blender.org/pypi/bpy/bpy-5.3.1-cp313-cp313-$A.whl"
  fi; diz "python: pronto"
fi
if quer web; then
  clona web/node_modules || true
  [ -d web/node_modules/three ] || (cd web && npm ci --silent --no-audit --no-fund)
  (cd web && npx playwright install chromium >/dev/null) ; diz "site: pronto"      # o navegador fica no cache do usuario, compartilhado entre projetos
fi
if quer basisu && ! clona ferramentas/bin && [ ! -x ferramentas/bin/basisu ]; then
  diz "compilando o basisu (~2 min)"; T=$(mktemp -d); uv pip install --quiet --python "$PY" cmake ninja
  git clone --quiet --depth 1 --branch v2_50 https://github.com/BinomialLLC/basis_universal "$T/b"
  { "$P/.venv/bin/cmake" -S "$T/b" -B "$T/o" -G Ninja -DCMAKE_MAKE_PROGRAM="$P/.venv/bin/ninja" -DCMAKE_BUILD_TYPE=Release && "$P/.venv/bin/cmake" --build "$T/o" --target basisu -j "${NUCLEOS:-4}"; } >"$T/log" 2>&1 || { tail -20 "$T/log"; exit 1; }
  mkdir -p ferramentas/bin; B=$(find "$T/b/bin" "$T/o" -type f -name basisu -perm -u+x | head -1); [ -n "$B" ] || { diz "a compilacao nao gerou o basisu"; exit 1; }; cp "$B" ferramentas/bin/basisu; rm -rf "$T"; diz "basisu: pronto"
fi
if quer acervo; then
  clona modelo/acervo || true
  if [ ! -s modelo/acervo/cache.pkl ]; then
    "$PY" modelo/baixar.py; [ ! -s modelo/acervo/.lista ] || curl -sL --fail --retry 3 --parallel --parallel-max 8 -A arch-viz-build/1.0 -K modelo/acervo/.lista
    "$PY" modelo/baixar.py | grep -q '^0 arquivos' || { diz "alguns arquivos do acervo nao vieram: rode de novo"; exit 1; }
    "$PY" modelo/acervo.py | tail -1
  fi; diz "acervo: pronto"
fi
if quer texturas; then
  clona modelo/saida/tex && cp "$DE/modelo/saida/tex_cores.json" modelo/saida/ 2>/dev/null || true
  mkdir -p modelo/saida; "$PY" modelo/texturas.py --atualiza | tail -1; diz "texturas: prontas"
fi
diz; estado
