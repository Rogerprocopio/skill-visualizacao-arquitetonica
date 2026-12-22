# Projeto de visualização arquitetônica

Do desenho do AutoCAD a uma visita 3D no navegador, com imagens fotorrealistas, descrição e narração.

| Pasta | O que tem |
|---|---|
| `original/` | Desenho recebido, só leitura, com a impressão digital (SHA-256) do arquivo |
| `dados/` | Desenho convertido, inventário e imagens das plantas. Tem dados pessoais do carimbo: não publicar |
| `projeto/` | **O que se edita:** arquitetura (`casa.json`), decoração (`decoracao.json`), textos (`apresentacao.json`), vistas, cores |
| `docs/` | Análise do desenho, decisões e descrição do imóvel |
| `modelo/` | Programas que montam o modelo, calculam a luz e conferem tudo |
| `render-ia/` | Capturas do modelo, pedidos, imagens recebidas e conferência |
| `web/` | Site da visita 3D |
| `narracao/` | Áudio completo, legenda e roteiro |
| `entrega/` | Pacote final, pronto para enviar ou publicar |

Tudo passa por um comando só, na pasta do projeto:

```
.venv/bin/python fluxo.py            # lista as etapas
.venv/bin/python fluxo.py estado     # o que já foi feito e o que está desatualizado
```

Para mudar um móvel ou uma cor: edite `projeto/decoracao.json`, rode `modelo`, `previa`, `luz` e `web`.
A arquitetura fica travada depois de aprovada. Para mudá-la: `fluxo.py trava --autoriza "motivo"`.
