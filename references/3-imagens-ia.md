# Etapa 3: imagens fotorrealistas

## O que sai do kit

- `render-ia/capturas/<id>.png`: imagem do modelo com luz correta, na câmera exata da vista. É ela que segura a geometria.
- `render-ia/pedidos.json` e `pedidos.md`: um prompt por vista, em inglês, com o que o projeto diz (vãos contados, materiais, móveis, orientação da luz), mais `evitar`, `proporcao` e `saida`.
- `--estilo "warm minimalism, travertine and oak"` muda a direção; `--ref pasta/` acrescenta fotos de referência da pessoa como imagens 2, 3..., só para estilo: `sala*.jpg` vale para a vista `sala`, `geral*.jpg` vale para todas.

Os prompts não têm nome, endereço nem dado do carimbo. Mantenha assim se os editar.

## Escolher o provedor

Qualquer um que aceite **imagem de referência** serve. O ideal é ter controle forte de estrutura. Só texto não serve: a casa sai outra.

| Provedor | Como | Observação |
|---|---|---|
| Higgsfield | conector MCP (ferramentas `higgsfield`) | abaixo, passo a passo |
| Outro com API ou MCP | mesma ideia: captura como referência + prompt | confira custo e licença antes |
| Manual | a pessoa sobe captura e prompt no site que preferir | entregue `pedidos.md`; ela devolve os arquivos em `render-ia/imagens/` |

## Higgsfield, passo a passo

1. Carregue as ferramentas (elas costumam vir adiadas): `balance`, `get_memory`, `models_explore`, `media_upload`, `media_confirm`, `estimate_image_cost`, `generate_image`, `generate_image_batch`, `jobs_wait`, `show_generation_by_ids`.
2. `balance`: créditos e plano. `get_memory`, uma vez, antes de criar.
3. `media_upload` com a lista de capturas → endereço de envio de cada uma → `curl -X PUT --upload-file render-ia/capturas/sala.png "<url>"` → `media_confirm` com tipo `image`. Use nomes neutros (`sala.png`), nunca o nome do cliente.
4. `estimate_image_cost` com os mesmos parâmetros da geração. É grátis. **Diga à pessoa: "N imagens, X créditos, saldo Y" e espere o sim.**
5. Teste com duas vistas. Parâmetros que funcionam:
   ```json
   {"model": "auto", "prompt": "<prompt do pedido>", "use_case": "edit", "aspect_ratio": "3:2", "resolution": "2k", "count": 1,
    "medias": [{"value": "<media_id da captura>", "role": "image_references"}]}
   ```
   A captura é sempre a **primeira** referência; fotos de estilo vêm depois. O campo `evitar` entra no fim do prompt (`Avoid: ...`).
6. Aprovadas as duas, `generate_image_batch` com o resto (até 12 por vez, cada uma com `index`), depois `jobs_wait` em chamadas curtas (até 15 s) até terminar.
7. Baixe cada resultado para `render-ia/imagens/<id>.png`, com o mesmo id da vista. É pelo nome que a conferência encontra o par.

Os nomes e parâmetros das ferramentas mudam: confie no esquema carregado, não nesta lista. Se a conta não tiver crédito, não sugira comprar como único caminho: ofereça o modo manual ou entregar só com as capturas.

## Conferir contra o projeto

`fluxo.py confere` sobrepõe os contornos do modelo à imagem recebida, procura cada vão pelo id e mede se a câmera andou.

| Veredito | O que fazer |
|---|---|
| IGUAL | ainda assim abra a folha: a medida não vê uma janela *a mais* numa parede lisa |
| OLHAR | olhe os vãos citados; costuma ser cortina ou planta na frente, às vezes um vão apagado |
| MUDOU | a câmera andou ou a construção é outra: quase sempre recusar |

Abra `render-ia/conferencia/<id>.jpg` e procure, nesta ordem: número de vãos e folhas; degraus; vigas e pilares; altura do teto; largura do cômodo; formato do telhado; coisa nova na parede vazia. Depois registre com `--aprova` ou `--recusa`. Só as aprovadas vão para a entrega.

## Quando a imagem desobedece

- **Inventou ou apagou vão**: diga o fato no começo do prompt: `The left wall has exactly one door and no window.` Repita a imagem errada como referência só se for corrigir um detalhe.
- **Mudou o enquadramento**: reforce `Keep the exact camera, crop and lens of Image 1`; tire palavras como `wide` e `panoramic`.
- **Ficou com cara de render**: peça textura e imperfeição (`subtle wear, real fabric weave`) e luz de um lado só. Evite empilhar adjetivos.
- **Duas vistas do mesmo cômodo não combinam**: gere a segunda usando a primeira aprovada como referência 2 (`same furniture, materials and light as Image 2`).
- Errou duas vezes na mesma vista? Mude a câmera em `vistas.json`, refaça a captura e tente de novo. Insistir igual só gasta crédito.

## Limites honestos

A imagem é uma ilustração do imóvel mobiliado, não uma foto dele. Diga isso onde ela for publicada (o LEIA-ME da entrega já traz uma frase). Não coloque pessoas reais, marcas nem vistas que o terreno não tem. As licenças de uso comercial são as do provedor e do plano da pessoa: informe, não garanta.
