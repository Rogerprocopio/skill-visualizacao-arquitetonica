# Etapa 4: aproximar o modelo das imagens

A visita 3D é o que a pessoa explora; a imagem de IA é a régua de qualidade. O trabalho é fazer a primeira parecer com a segunda, sem tocar na arquitetura.

## Como comparar

Abra captura e imagem aprovada da mesma vista, lado a lado, e escreva uma lista do que chama atenção à primeira vista. Trate nesta ordem, que é a do ganho visual por esforço:

1. **Luz**: claro e escuro, de onde vem, quente ou fria, sombras de contato. `luz_ambientes` (posição e potência dos spots), pendentes, arandelas, perfis de LED, cortinas, `sol`.
2. **Grandes superfícies**: cor da parede, piso, forro, bancada. `fluxo.py refina` mede e propõe.
3. **Móveis principais**: modelo, proporção, posição, tecido. Uma peça grande certa vale mais que dez enfeites.
4. **Camada de vida**: tapete, almofadas, quadros, livros, plantas, louça. É o que separa "maquete" de "casa".
5. **Exterior**: jardim denso nas bordas, grama, pedras, luz de jardim, piscina, fachada.

## Cores a partir das imagens

```bash
.venv/bin/python fluxo.py refina                       # propõe: render-ia/refino.jpg
.venv/bin/python fluxo.py refina --aplica parede,piso_madeira
```

A ferramenta compara cada material na imagem e na captura e desconta a diferença geral de exposição. Olhe `refino.jpg` antes de aplicar: material que aparece pouco, ou só na sombra, engana. As cores vão para `projeto/materiais.json`; o catálogo do kit não muda.

## O ciclo

```bash
.venv/bin/python fluxo.py modelo && .venv/bin/python fluxo.py valida && .venv/bin/python fluxo.py previa sala cozinha
```

Mexa em um grupo de coisas por vez, para saber o que ajudou. Três rodadas é um bom teto. `valida` avisa se um móvel novo tapou porta ou janela.

Não copie da imagem aquilo que o projeto não tem: sanca, viga aparente, rebaixo de gesso, claraboia. Se a pessoa gostar de algum deles, é mudança de projeto: ela decide, talvez com quem assinou a arquitetura.

## Luz calculada

- `luz --qualidade rascunho` (minutos): para ver a visita e aprovar. Tem ruído nas paredes, e é esperado.
- `luz --qualidade final` (de 1 a algumas horas): rode em segundo plano, com o computador na tomada e sem dormir (`caffeinate -i` no Mac). Se parar no meio, `--continua` retoma do que falta.
- São três conjuntos: dia, tarde e luz artificial. `--modos tarde` recalcula só um deles, se a geometria não mudou.
- Mudou móvel, cor ou parede? A luz rebatida muda junto. `fluxo.py estado` avisa quando ela ficou para trás.

Depois, sempre `fluxo.py web`, e `visao` se você mexeu em paredes ou vãos.

## Olhar de verdade

```bash
.venv/bin/python fluxo.py fotos /tmp/fotos hora=tarde ext aerea sala cozinha
```

Abre o site num navegador e fotografa (`ext`, `aerea`, `corte-<pavimento>` ou o id de um ambiente; sem nomes, todos; `hora=dia|tarde|noite`). Compare com as imagens aprovadas uma última vez, nos três horários. Defeito que só aparece aqui: mancha escura em canto, luz vazando por baixo de parede, vidro opaco, planta atravessando muro.
