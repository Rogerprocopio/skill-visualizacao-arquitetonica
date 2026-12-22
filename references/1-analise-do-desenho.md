# Etapa 1: ler o desenho

O objetivo é chegar à etapa 2 sabendo de onde veio cada número. Um erro de leitura aqui atravessa tudo: imagem, texto e narração.

## 1. Converter

`novo_projeto.py --cad` já converte DWG com o `dwg2dxf` (LibreDWG). Se ele não existir ou falhar:

- macOS: `brew install libredwg` (mexe no sistema: peça autorização). Linux: pacote `libredwg-tools`, ou compile.
- Peça o arquivo em DXF, ou em DWG 2010–2018 (no AutoCAD: `SALVARCOMO`). DWG 2018+ com objetos de Revit/Civil às vezes perde partes.
- Só tem PDF ou imagem? Dá para seguir lendo as cotas escritas e montando `casa.json` à mão, mas `sobrepoe` não funciona. Avise a pessoa de que a prova automática de fidelidade fica de fora.

O conversor avisa erros que quase sempre são inofensivos. Confira mesmo assim: a contagem de textos do inventário faz sentido? As pranchas estão inteiras?

## 2. Inventariar

`ferramentas/inventario.py` grava `dados/inventario.md` e `dados/textos.csv`:

- **Unidade.** O cabeçalho do arquivo erra com frequência (diz milímetros num desenho em metros). A ferramenta deduz pela largura das portas. Confirme com uma cota escrita.
- **Desenhos encontrados.** Janelas em metros, prontas para `plota.py` e `esboca.py`. Molduras e ruas longas são ignoradas para não juntar duas pranchas.
- **Ambientes e áreas**, layers e textos que decidem dúvidas (pé-direito, nível, inclinação, telha).
- **Dados pessoais** vão para `dados/privado.txt`. Abra o carimbo em imagem e acrescente os nomes que faltarem: nome solto, sem "Proprietário:" na frente, escapa da busca.

## 3. Olhar tudo em imagem

```bash
.venv/bin/python ferramentas/plota.py terreo.png 0,0,14,28 2400 corte.png 60,0,75,8 2400
```

`--layers A,B` mostra só alguns layers; `--sem A,B` esconde. Uma janela de 12 × 12 m em 2400 px deixa as cotas legíveis. Aproxime onde houver dúvida: vale mais plotar de novo do que supor.

| Prancha | O que tirar dela |
|---|---|
| Planta de cada pavimento | paredes, vãos com medida (`0,80 x 2,10`; `2,00 x 1,20 / 1,00` = largura x altura / peitoril), nomes, áreas, desníveis, escada (conte os espelhos) |
| Cortes | piso de cada pavimento, pé-direito, espessura de laje, peitoris, altura de guarda-corpo, inclinação do telhado, perfil do terreno |
| Fachadas | alturas e divisões das esquadrias, revestimentos, platibanda |
| Cobertura | contorno com beiral, águas, inclinação, material |
| Implantação ou locação | lote, recuos, norte, muros, portões, piscina, níveis do terreno |
| Quadros | área por pavimento, tabela de esquadrias, especificação de acabamento |

## 4. Rascunho automático

```bash
.venv/bin/python ferramentas/esboca.py terreo=x0,y0,x1,y1 terreo=ox,oy superior=x0,y0,x1,y1 superior=ox,oy
```

Quatro números são a janela da planta; dois números, a origem. **A origem é o mesmo ponto físico em todos os pavimentos** (um canto da casa ou do lote que se repete nas plantas), senão os andares ficam desalinhados. Com lote, use o canto frontal esquerdo dele.

Sai `projeto/casa.rascunho.json`, com a lista `notas.duvidas`, e `dados/img/esboco_<pav>.png`. Copie para `projeto/casa.json` só o que você conferiu na imagem.

O que esperar:

- **Desenho organizado** (layer próprio de parede, blocos de porta): quase tudo certo. No teste, 20 de 21 vãos idênticos ao original; o que faltou era uma altura que o desenho não trazia, apontada como dúvida.
- **Desenho bagunçado** (paredes, móveis e piso no mesmo layer): as paredes saem quase todas; portas e ambientes precisam de você. Ajude com `--paredes LAYER` e `--esp .15,.10` (as espessuras cotadas).
- Se atrapalhar mais que ajudar, escreva `casa.json` lendo as cotas. São poucas dezenas de linhas, e `sobrepoe` confere cada uma.

## 5. Decidir e registrar

Quando duas fontes se contradizem, a ordem é: cota escrita > medida no desenho > texto de área > quadro. Exceção: se a cota não fecha com as vizinhas e a medida fecha, a cota foi digitada errado.

Registre cada divergência em `docs/ANALISE.md` e em `casa.json > divergencias`:

```json
{"onde": "suite", "diz": "quadro 18,50 m²; planta 18,29 m²", "adotado": "planta", "motivo": "as cotas fecham com 18,29"}
```

Se `onde` for o id do ambiente, `valida` deixa de avisar sobre ele.

**Pergunte** quando a escolha muda parede, vão, nível, escada ou telhado e as pranchas não resolvem. Mande a imagem recortada da dúvida e duas opções concretas. O que não muda a arquitetura (sentido de abertura de porta, modelo de esquadria), decida e registre.
