---
name: visualizacao-arquitetonica
description: Transforma um projeto arquitetônico do AutoCAD (DWG ou DXF) em uma apresentação imobiliária digital completa - modelo 3D fiel às medidas, visita interativa no navegador (por dentro e por fora, com dia, tarde e noite), imagens fotorrealistas por IA (Higgsfield ou outro provedor), descrição do imóvel, narração em áudio e tour guiado, tudo num pacote pronto para publicar. Use sempre que alguém trouxer uma planta, um DWG ou um DXF de casa, apartamento ou empreendimento e quiser ver em 3D, renderizar, mobiliar, decorar, fazer maquete eletrônica, tour virtual, visita 3D, material de venda, lançamento imobiliário ou narração do imóvel, mesmo que não fale em "skill" nem cite todas as etapas. Use também para continuar um projeto criado por ela - trocar móveis, cores, vistas, voz, textos ou refazer imagens. Also for English requests such as "turn my floor plan into a 3D walkthrough", "archviz from DWG" or "virtual tour of a house".
---

# Visualização arquitetônica: do DWG ao pacote de apresentação

Recebe um desenho do AutoCAD e entrega uma pasta `entrega/` com: visita 3D para navegador, imagens fotorrealistas, descrição, narração e o projeto web pronto para publicar. **Publicar não faz parte da skill**: o pacote sai preparado, e quem publica é a pessoa.

O trabalho pesado já está programado em `assets/kit/`. O que cabe a você é o que programa nenhum faz bem: ler o desenho, decidir nas dúvidas, olhar as imagens com senso crítico e escrever os textos.

## Princípios

**A arquitetura é da pessoa, não sua.** Paredes, vãos, níveis, escadas e telhado vêm do desenho e não mudam para a imagem ficar mais bonita. Se algo no projeto parecer errado, avise; não corrija sozinho. Móveis, cores, plantas e luz são proposta sua e podem mudar à vontade. O kit ajuda: depois da etapa 2 a arquitetura fica travada, e qualquer mudança nela exige registrar quem autorizou.

**Confira medindo, não de memória.** Cada etapa tem uma ferramenta de conferência que falha quando algo está errado. Uma etapa só termina quando a dela passa *e* você olhou o resultado em imagem.

**Não gaste dinheiro sem autorização.** Imagem e voz por IA consomem créditos. Consulte saldo e custo (é grátis), diga o valor e espere o sim. Autorização para usar um serviço não é autorização para comprar plano.

**O desenho tem dados pessoais.** Carimbos trazem nome, CPF, telefone, endereço e registro profissional. O DWG, o DXF e a pasta `dados/` nunca são publicados, versionados nem enviados a serviços externos. Nada disso entra em prompt, nome de arquivo, título ou narração. O nome público do imóvel é a pessoa quem escolhe.

**Diga o que é fato e o que é proposta.** A descrição só cita o que o modelo comprova. No relatório final, separe o que foi verificado do que não foi.

## Antes de começar

Peça de uma vez só o que faltar, explicando para que serve. Siga com o padrão se a pessoa não responder ou pedir autonomia:

| O que | Para que serve | Padrão |
|---|---|---|
| Arquivo DWG ou DXF | Fonte de todas as medidas | sem padrão: é indispensável |
| Nome público do imóvel | Título da visita e da narração | "Residência Exemplo", nunca o nome do cliente |
| Estilo, fotos ou renders de referência | Direção da decoração | contemporâneo, tons quentes |
| Provedor de imagem e limite de gasto | Etapa 3 | perguntar antes da primeira imagem paga |
| Provedor e tipo de voz | Etapa 5 | voz masculina, tom profissional; rascunho grátis no Mac |
| Autorização para instalar | ~1,7 GB na pasta do projeto; LibreDWG vai para o sistema | perguntar |

## Criar o projeto

`<skill>` é a pasta deste arquivo. O projeto nasce em pasta própria, fora da skill:

```bash
python3 <skill>/scripts/novo_projeto.py ~/Documents/nome-do-projeto --cad "/caminho/planta.dwg"
<skill>/scripts/prepara_ambiente.sh ~/Documents/nome-do-projeto            # 5 a 10 min na primeira vez
```

- O original é copiado para `original/` só para leitura, com SHA-256. O arquivo recebido não é tocado.
- Já existe outro projeto feito com a skill nesta máquina? Acrescente `--reaproveita <pasta dele>`: cai para menos de 1 min.
- `--confere` mostra o que falta. `--exemplo`, no lugar de `--cad`, cria a Casa Exemplo, útil para testar a instalação.
- Se a pasta indicada pela pessoa já for um projeto da skill (tem `fluxo.py`), não crie outro: rode `fluxo.py estado` e continue de onde parou.

Dali em diante, tudo passa por um comando, sempre na pasta do projeto:

```bash
.venv/bin/python fluxo.py            # lista as etapas
.venv/bin/python fluxo.py estado     # o que está feito e o que ficou desatualizado
```

Você edita só `projeto/*.json` e `docs/`. Quase nunca é preciso mexer nos programas; para uma peça sob medida existe `projeto/especial.py` (veja a referência 2).

## Etapa 1: analisar o desenho

Leia `references/1-analise-do-desenho.md`.

```bash
.venv/bin/python ferramentas/inventario.py                                  # desenhos, títulos, ambientes, layers, dados pessoais
.venv/bin/python ferramentas/plota.py terreo.png x0,y0,x1,y1 2400           # veja cada planta, corte e fachada
.venv/bin/python ferramentas/esboca.py terreo=x0,y0,x1,y1 terreo=ox,oy      # primeiro rascunho de casa.json, com dúvidas listadas
```

Olhe **todas** as pranchas em imagem: plantas, cortes, fachadas, cobertura, implantação e quadros. Níveis e pés-direitos estão nos cortes; telhado e norte, nas outras pranchas. Preencha `docs/ANALISE.md`, com as divergências do próprio projeto e o que você adotou. Confira também `dados/privado.txt`: acrescente os nomes do carimbo que a ferramenta não achou.

**Pronto quando:** cada ambiente, vão, nível e escada tem uma origem anotada (cota, texto ou medida no desenho) e as dúvidas que mudam a arquitetura foram perguntadas.

## Etapa 2: modelar

Leia `references/2-modelagem.md` (formato de `casa.json` e `decoracao.json`).

```bash
.venv/bin/python fluxo.py valida        # áreas contra o quadro do projeto, vãos, escadas, móveis
.venv/bin/python fluxo.py sobrepoe terreo=ox,oy superior=ox,oy   # prova de fidelidade, parede por parede
.venv/bin/python fluxo.py modelo && .venv/bin/python fluxo.py sugere      # monta e propõe a primeira decoração
.venv/bin/python fluxo.py modelo && .venv/bin/python fluxo.py circulacao  # dá para chegar a pé em tudo?
.venv/bin/python fluxo.py vistas && .venv/bin/python fluxo.py previa      # imagens rápidas de cada ambiente
```

`sobrepoe` põe o modelo em cima do desenho original e mede parede por parede. Abra as imagens `dados/img/sobrepoe_*.png` mesmo quando ela passa: escada, vazio e nome de ambiente só se conferem com os olhos. Compare também a volumetria com as fachadas e os cortes.

Depois mostre à pessoa as plantas sobrepostas, duas ou três prévias e a lista de divergências, e congele: `fluxo.py trava --congela`. Se ela pediu para seguir sem parar, congele assim mesmo e deixe escrito em `docs/ANALISE.md` que a aprovação dela está pendente.

**Pronto quando:** `valida` sem erros e com cada aviso explicado, `sobrepoe` sem diferenças (ou com elas justificadas), `circulacao` ok, arquitetura travada.

## Etapa 3: imagens fotorrealistas

Leia `references/3-imagens-ia.md` (envio ao Higgsfield passo a passo, outros provedores, custo).

```bash
.venv/bin/python fluxo.py capturas      # referências com boa luz, uma por vista
.venv/bin/python fluxo.py pedidos       # um prompt por vista, em render-ia/pedidos.json
# envie captura + prompt ao provedor e salve em render-ia/imagens/<id>.png
.venv/bin/python fluxo.py confere       # compara cada imagem com o projeto
.venv/bin/python fluxo.py confere --aprova sala,cozinha      # ou --recusa
```

Comece por **duas** vistas (uma externa e uma interna), mostre à pessoa e só então faça o lote. Isso evita pagar vinte imagens no estilo errado.

`confere` acha as suspeitas; quem decide é você, abrindo `render-ia/conferencia/<id>.jpg`. Geradores de imagem adoram acrescentar janelas, apagar portas e alargar salas. Uma imagem linda com uma janela que não existe vira propaganda enganosa: recuse e refaça.

**Pronto quando:** cada vista importante tem uma imagem aprovada, ou a pessoa decidiu ficar sem ela.

## Etapa 4: refinar o modelo

Leia `references/4-refinamento.md`.

Ponha imagem de IA e captura lado a lado e liste as diferenças por impacto: luz, materiais, móveis, objetos, jardim. Traduza em `projeto/decoracao.json` e `projeto/materiais.json`. `fluxo.py refina` lê as cores das imagens aprovadas e propõe ajustes.

```bash
.venv/bin/python fluxo.py refina && .venv/bin/python fluxo.py refina --aplica todos   # ou só alguns materiais
.venv/bin/python fluxo.py modelo && .venv/bin/python fluxo.py valida && .venv/bin/python fluxo.py previa
```

Duas ou três rodadas costumam bastar; pare quando a diferença que sobra for do gerador, não do modelo. A trava garante que nada disso mexeu na arquitetura. Se as capturas mudaram muito, refaça as imagens de IA que forem para a entrega, para o pacote ser coerente.

Então calcule a luz e gere a visita:

```bash
.venv/bin/python fluxo.py luz --qualidade rascunho && .venv/bin/python fluxo.py web     # minutos: para aprovar
.venv/bin/python fluxo.py luz --qualidade final && .venv/bin/python fluxo.py web        # longo: rode em segundo plano
```

**Pronto quando:** as prévias lembram as imagens aprovadas e o site abre com a luz calculada.

## Etapa 5: descrição e narração

Leia `references/5-descricao-e-narracao.md`.

```bash
.venv/bin/python fluxo.py descricao               # fatos em docs/fatos.md e rascunho de projeto/apresentacao.json
.venv/bin/python fluxo.py descricao --confere     # depois de reescrever: números e promessas batem com o modelo?
.venv/bin/python fluxo.py narra --provedor say    # rascunho grátis no Mac, para ouvir o ritmo
.venv/bin/python fluxo.py narra --ver             # quantos caracteres a voz definitiva vai gastar
.venv/bin/python fluxo.py narra --provedor elevenlabs && .venv/bin/python fluxo.py web
```

O rascunho automático é correto e burocrático. Reescreva com a sua voz, só com o que está em `docs/fatos.md`.

**Pronto quando:** `--confere` passa, a pessoa aprovou texto e voz (ou pediu autonomia) e cada parada do tour tem a sua fala.

## Etapa 6: entregar

Leia `references/6-entrega.md`.

```bash
.venv/bin/python fluxo.py testa && .venv/bin/python fluxo.py testa --movel     # um de cada vez
.venv/bin/python fluxo.py testa --tour                                          # assiste ao tour inteiro
.venv/bin/python fluxo.py entrega                                               # monta, confere e varre dados pessoais
```

Assista à visita você também, com `fotos`, antes de dizer que está pronta. `entrega` se recusa a montar o pacote enquanto houver pendência; `--rascunho` monta assim mesmo e lista as pendências no LEIA-ME.

## Quando parar e perguntar

- Vai gastar créditos, comprar algo ou instalar no sistema.
- O desenho se contradiz em algo que muda parede, vão, nível, escada ou telhado, e as outras pranchas não resolvem.
- Só dá para atender um pedido mexendo na arquitetura travada.
- Falta informação que você teria de inventar para afirmar em público: preço, endereço, metragem oficial, vagas, condomínio.

No resto, decida, registre em `docs/ANALISE.md` e siga.

## Tempos (Mac com chip Apple e 8 GB, casa de 150 m²)

| Etapa | Tempo de máquina |
|---|---|
| Instalar na primeira vez / reaproveitar | 5 a 10 min / 1 min |
| `valida`, `sobrepoe`, `modelo`, `circulacao` | segundos |
| `previa` / `capturas` | ~10 s / ~1 min por vista |
| `luz` rascunho | 2 a 5 min |
| `luz` final | estimativa, não medida por inteiro: de 30 min a algumas horas; se cair, `--continua` retoma |
| `web` | 1 a 2 min |
| `testa` / `testa --tour` | 1,5 min / a duração do tour |

Rode uma tarefa pesada por vez: Blender e navegador de teste disputam a mesma placa de vídeo.

## Relatório final

Curto e na língua da pessoa: onde está a pasta `entrega/` e como abrir; o que tem nela; divergências do projeto e o que foi adotado; o que foi testado e o que não foi; limites e licenças (créditos de voz e de modelos 3D, uso comercial do plano de voz); o que melhorar depois. Diga que a publicação fica por conta dela e que `entrega/projeto-web` está pronta para Vercel e similares.

## Deu problema?

`references/problemas-conhecidos.md` tem os erros já encontrados e a saída de cada um. Vale olhar antes de investigar do zero.
