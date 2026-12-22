# Etapa 6: testar e entregar

## Testes, nesta ordem

| Comando | O que confere |
|---|---|
| `testa` | abre num navegador real: todos os ambientes, colisão em 8 direções, horários, luzes, medida, ficha, tour, erros no console, quadros por segundo |
| `testa --movel` | o mesmo em tela de celular, com toque |
| `testa --tour` | assiste ao tour inteiro em tempo real e confirma que cada fala termina |
| `visao` | o recorte de cada ambiente não esconde nada que deveria aparecer |
| `fotos <pasta>` | para os seus olhos |

Rode um por vez: dois navegadores disputando a placa de vídeo dão falso "lento". Firefox e Safari: em `web/`, `PLAYWRIGHT_BROWSERS_PATH=$PWD/.navegadores npx playwright install firefox webkit`; depois `PLAYWRIGHT_BROWSERS_PATH=$PWD/web/.navegadores NAVEGADOR=webkit .venv/bin/python fluxo.py testa`. Celular simulado não é celular de verdade: peça que a pessoa abra num aparelho e diga no relatório se isso foi feito.

## Montar

`fluxo.py entrega` cria:

```
entrega/
  LEIA-ME.md          como abrir, o que tem, créditos, limites
  abrir.command .bat  abre a visita no navegador (Mac/Linux e Windows)
  modelo-3d/          visita pronta: arquivos estáticos
  imagens/            fotorrealistas aprovadas, sem metadados
  descricao/          .md e .txt
  narracao/           áudio completo, falas, legenda SRT, roteiro
  projeto-web/        código da visita, versões fixas, vercel.json
  manifesto.json      data, tamanhos, imagens incluídas e pendências
```

A visita precisa de um servidor, mesmo local: abrir `index.html` com dois cliques mostra tela vazia. Por isso existe o `abrir.command`.

O script **não monta** se faltar imagem aprovada, luz final, narração definitiva, trava da arquitetura ou se algo estiver desatualizado. `--rascunho` monta e lista as pendências no LEIA-ME: use para mostrar o andamento, não para entregar em silêncio algo incompleto.

No fim, uma varredura procura CPF, CNPJ, e-mail, telefone, registro profissional, CEP, arquivos CAD, localização em foto e os termos de `dados/privado.txt`. Se achar, desfaz a entrega e diz onde. Corrija na origem, nunca só na cópia.

## Publicação (fora do escopo)

`projeto-web/` sai pronta para Vercel, Netlify, Cloudflare Pages ou qualquer hospedagem de arquivos estáticos: comando `npm run build`, pasta `dist`. `modelo-3d/` já é o resultado compilado e pode ser enviada direto. A skill não publica. Se a pessoa pedir a publicação, é outra tarefa: confirme conta, nome público e se o link pode ser aberto por qualquer um. Nunca suba a pasta do projeto inteira: `original/` e `dados/` têm os dados do cliente.

## Guardar

Quer versionar? `git init` na pasta do projeto: o `.gitignore` do kit já deixa de fora o DWG, `dados/`, `original/` e o que se gera de novo. Confira com `git status` antes do primeiro commit. Repositório remoto, só se a pessoa pedir.

## Licenças para informar

- Texturas, móveis, plantas e céus: Poly Haven, CC0.
- Automóvel: Khronos glTF Sample Assets (CarConcept), **CC BY 4.0: exige crédito**, que já aparece na ficha do site. Sem carro na cena, some a obrigação.
- Visor: three.js e three-mesh-bvh (MIT); fontes Manrope e Cormorant Garamond (OFL); compressão Basis Universal (Apache 2.0).
- Voz e imagens: as regras do provedor e do plano da pessoa.
