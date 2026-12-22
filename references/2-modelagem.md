# Etapa 2: modelar

## Índice
1. Convenções · 2. `casa.json` · 3. `decoracao.json` · 4. Conferir · 5. Peça sob medida · 6. Apartamentos e empreendimentos · 7. O que o kit não faz

Exemplo completo e comentável: `<skill>/assets/exemplo/` (casa fictícia de dois pavimentos).

## 1. Convenções

Metros. `x` para a direita, `y` para o fundo, `z` para cima. **A frente do lote é `y` mínimo**: se o desenho estiver virado, gire as coordenadas ao transcrever. O zero de `z` costuma ser o piso do térreo. Lados: `-x` esquerda, `+x` direita, `-y` frente, `+y` fundos.

Forma de uma área: `"ret": [x0,y0,x1,y1]`, `"rets": [[...],[...]]` ou `"poligono": [[x,y],...]`.

## 2. `projeto/casa.json`: a arquitetura

```json
{
 "nome": "Residência Exemplo", "tipo": "casa", "norte": 100, "hemisferio": "sul",
 "lote": [[0,0],[12,0],[12,26],[0,26]],
 "terreno": {"pontos": [[0,0,-0.45],[12,0,-0.35],[12,26,0],[0,26,-0.05]], "mat": "grama"},
 "laje_cobertura": 0.12,
 "pavimentos": [{"id": "terreo", "nome": "Térreo", "piso": 0.0, "pe": 2.8}, {"id": "superior", "nome": "Superior", "piso": 3.0, "pe": 2.7}],
 "notas": {"origem": {"terreo": [2400.0, 1800.0], "superior": [2430.0, 1800.0]}}
}
```

| Chave | O que é |
|---|---|
| `tipo` | `casa` ou `apartamento` (com `andar`, para a vista pela janela) |
| `norte` | direção do norte no desenho, em graus a partir de +x, no sentido anti-horário (90 = para cima). Define o sol |
| `terreno` | `pontos` com cota (3 ou mais, para terreno inclinado) ou `z` único |
| `pavimentos` | `piso` = cota do piso acabado; `pe` = pé-direito. Subsolo tem `piso` negativo |
| `notas.origem` | origem de cada pavimento no desenho, usada por `sobrepoe` |

**Paredes**: `{"pav", "eixo": [x0,y0,x1,y1], "esp": 0.15}`, pelo **eixo**, de eixo a eixo. As pontas se prolongam meia espessura para fechar os cantos; `"cantos": false` desliga. Também aceita `ret` e `poligono`. Com `"alt": 1.1` vira mureta. Qualquer ângulo serve. Pilar: `"pilares": [{"pav", "em": [x,y], "lado": [0.2,0.4], "rot": 0}]` ou `"raio"`.

**Divisas**: `{"pav", "de": [x,y], "ate": [x,y]}` separa ambientes sem parede entre eles (sala e escada, sala e cozinha integradas com áreas próprias).

**Ambientes**: `{"id", "nome", "pav", "ponto": [x,y], "tipo", "area_projeto": 18.29}`. O `ponto` é qualquer lugar dentro do espaço fechado; o contorno sai das paredes. Sem paredes em volta (varanda, terraço), use `ret` ou `poligono` com `"externo": true`.

- `area_projeto`: a área escrita no desenho. **Preencha sempre que existir**; é a conferência mais forte que há.
- `tipo`: sala, jantar, cozinha, gourmet, suite, quarto, infantil, bebe, closet, banheiro, lavabo, servico, escritorio, circulacao, escada, varanda, garagem, deposito.
- `molhado` (revestimento de banheiro), `coberto: false` (varanda descoberta), `cota` (desnível em relação ao pavimento), `forro` ou `pe` (altura própria), `duplo: true` (pé-direito duplo), `escada: true`.

**Vãos**: `{"id", "pav", "tipo", "em": [x,y], "larg", "alt", "peitoril"}`, com `em` no centro do vão, sobre o eixo da parede.

- `tipo`: `porta`, `correr` e `porta_vidro` (passáveis, até o chão), `vao` (passagem livre), `janela`, `maximar`, `basculante`, `fixo`, `portao`.
- `"entrada": true` na porta principal: é por ela que a visita começa.
- Porta: abre para o cômodo menor por padrão. Para seguir o desenho: `"abre": "+"/"-"` e `"dobra": "+"/"-"`, ou `"dobradica": [x,y]` e `"folha_aberta": [x,y]`, lidos do arco.
- `folhas` (número), `montantes` (vidro fixo), `recolhe` (`+`/`-`, lado em que as folhas ficam), `aberta: false`.

**Vazios** na laje: `{"pav": "superior", "ret": [...]}`, no pavimento **de cima**, com a abertura da escada ou do pé-direito duplo.

**Escadas**:

```json
{"id": "escada", "de": "terreo", "para": "superior", "larg": 1.1,
 "lances": [{"de": [7.18,7.86], "ate": [9.34,7.86], "espelhos": 9, "guarda_lados": ["dir"]},
            {"de": [9.29,6.66], "ate": [7.40,6.66], "espelhos": 8, "guarda_lados": ["dir"]}],
 "patamares": [{"ret": [9.34,6.075,10.325,8.425]}]}
```

Cada lance vai do primeiro ao último espelho, pelo eixo, no sentido da subida. A soma dos `espelhos` vence o desnível inteiro. Escada externa: `z0` e `z1` no lugar de `de` e `para`. `guarda`: vidro, metal ou corrimao.

**Guarda-corpos**: `{"pav", "pts": [[x,y],...], "tipo": "vidro|metal", "alt": 1.1, "base": -0.03}`.

**Coberturas**: `{"tipo": "quatro_aguas|duas_aguas|uma_agua|plana", "ret": [...], "inclinacao": 30, "mat": "telha_ceramica"}`.

- O contorno já inclui o beiral. `inclinacao` em %. `cumeeira` (`x` ou `y`) para duas águas; `cai` (frente, fundos, esquerda, direita) para uma água; `base` para a altura do beiral; `platibanda` (m) para a plana.
- Telhado em L ou T: some mais de um. Sem `coberturas`, a laje fica plana com platibanda.
- `mat`: telha_ceramica, telha_cer_clara, telha_cer_cinza, telha (metálica).

**Externos** (o primeiro da lista vence onde houver sobreposição; o resto do lote vira jardim):

- `piso`, `deck`, `rampa`, `jardim`, `terra`, `seixo`: forma + `z` ou `pontos` com cota.
- `piscina`: forma, `z`, `prof`, `prainha: {"ret", "prof"}`, `borda`.
- `degraus`: `de`, `ate`, `larg`, `n`, `z0`, `z1`.
- `muro`: `pts`, `alt` (ou `topo` em cota fixa), `frente: true` (pode ser ocultado na visita), `vaos: [{"em", "larg", "alt", "tipo": "social|carro"}]`.
- `guarda`: guarda-corpo externo.

`entorno`: `{"tipo": "urbano|campo|cidade|nenhum"}`. Vizinhos e prédios são volumes neutros, sem relação com construções reais.

## 3. `projeto/decoracao.json`: a proposta

`fluxo.py sugere` escreve a primeira versão, respeitando portas, janelas, escadas e circulação. Se um móvel fecha a passagem entre duas portas (menos de 60 cm livres), ele é retirado e o comando avisa ("tirei ..."). É ponto de partida: olhe e melhore. `--estilo contemporaneo|aconchegante|minimalista`; `--so sala,suite` refaz só alguns; `--sobrescreve` recomeça do zero.

- **`moveis`**: `{"peca", "amb", ...}`. Encostado na parede: `"lado": "+x", "pos": 12.4` (`pos` é a coordenada ao longo da parede). Solto: `"x", "y", "rot"` (graus). Fora de casa, sem `amb`. Medidas `L`, `P`, `H` e opções de cada peça: `fluxo.py catalogo`.
- **`acabamentos`**: `piso`, `piso_molhado`, `piso_externo`, `parede`, `parede_molhado`, `forro`, `rodape`, `esquadria`, `porta`, `porta_entrada`, `soleira`, `escada`, `guarda_corpo`, `fachada`. `fachada` aceita trechos: `{"padrao": "branco", "trechos": [{"lado": "frente", "de": 2, "ate": 6, "z0": 0, "z1": 2.8, "mat": "ripado"}]}`.
- **`ambientes`**: troca acabamentos de um cômodo: `{"suite": {"piso": "piso_madeira"}}`.
- **`paredes_destaque`**: `{"amb", "lado", "de", "ate", "z0", "z1", "mat"}`.
- **`cortinas`**: `"auto"` ou `[{"vao": "J08", "tipo": "pano|voal|laco", "mat"}]`.
- **`luz_ambientes`**: `{"padrao": "auto", "sala": {"em": [[x,y],...], "pot": 13}, "varanda": "nenhuma"}`.
- **`plantas`**: `{"tipo", "em": [x,y], "esc"}` com arbusto, capim, roseta, folhagem, palmeira, palmeira_imperial, arvoreta, pedra, luz; `cerca` e `trepadeira` usam `de` e `ate`. `jardim_automatico: false` desliga os canteiros automáticos.
- **`sol`**: `{"tarde": {"bussola": 285, "el": 11}}`, se quiser outro horário.

Materiais: nomes em `modelo/materiais.json` (170). Para mudar ou criar um só neste projeto, `projeto/materiais.json`: `{"parede": {"cor": "#d8d2c8"}, "azulejo_azul": {"cor": "#3f6a86", "rug": 0.3}}` (`rug` aspereza de 0 a 1; `met` metal; `tex` textura existente, com `esc` em metros).

## 4. Conferir

| Comando | O que prova |
|---|---|
| `valida` | áreas contra o desenho (tolerância de 1% ou 0,10 m²), sobreposições, vãos fora da parede, altura livre e contagem da escada, móveis na passagem, dados pessoais |
| `sobrepoe` | cada face de parede e cada batente coincide com uma linha do desenho (2 cm). Diz para onde deslocar o que está errado |
| `circulacao` | uma pessoa de 24 cm de raio, saindo da porta de entrada, chega andando a todos os ambientes |
| `previa` | os seus olhos: proporção, peças atravessadas, ambientes escuros, câmera ruim |

Aviso não é erro, mas cada um pede uma decisão. Escada com pisada de 23 cm pode ser do projeto: registre e avise a pessoa, sem corrigir por conta própria.

`vistas` escolhe as câmeras; ajuste `projeto/vistas.json` à mão e marque `"fixa": true` para ele não refazer.

## 5. Peça sob medida

Algo que o catálogo não tem (pergolado, lareira do projeto, bancada especial): crie `projeto/especial.py` com `def monta(C):` e use as funções de `modelo/geo.py` e `modelo/pecas.py`. Veja em `modelo/catalogo.py` como as peças são feitas. Exemplo mínimo:

```python
from geo import caixa, junta
def monta(C):                      # pergolado: ripas de madeira sobre a varanda
    C.add(junta([caixa(.06, 3.0, .15).mover(2+i*.4, 18, 2.6) for i in range(12)]), "freijo", "ext", "ext")
```

## 6. Apartamentos e empreendimentos

- **Apartamento**: `"tipo": "apartamento"`, `"andar": 8`, sem `lote`. Só a unidade é modelada, com a cidade em volta como volume neutro. A porta de entrada fica fechada, porque o corredor do prédio não faz parte do modelo.
- **Empreendimento com várias tipologias**: um projeto por tipologia, reaproveitando o ambiente (`--reaproveita`), e outro para as áreas comuns, se houver desenho delas. Um único modelo com dezenas de unidades passa do que um celular aguenta.
- Acima de 28 ambientes, o visor perde uma otimização e fica mais pesado: teste no celular.

## 7. O que o kit não faz

Telhado curvo, parede curva (aproxime por segmentos), escada caracol, laje inclinada, estrutura e instalações. Diga isso à pessoa quando o projeto tiver algum deles, em vez de simplificar em silêncio.
