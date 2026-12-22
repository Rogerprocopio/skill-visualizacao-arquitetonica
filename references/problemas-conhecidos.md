# Problemas conhecidos

## Desenho
- **Tudo minúsculo ou gigante**: a unidade do cabeçalho está errada. `inventario.py` deduz pelas portas; confirme com uma cota.
- **Porta espelhada abre para o lado errado**: bloco com escala negativa. O leitor já trata; confira no `sobrepoe`.
- **Andares desalinhados**: a origem de cada planta não é o mesmo ponto físico. Use um canto que aparece nas duas.
- **Texto com `%%c`, `\P` ou quadradinhos**: fonte SHX. O texto bruto está em `dados/textos.csv`.
- **Prancha vazia no `plota`**: pode estar no layout (paper space) ou em referência externa (XREF) que não veio. Peça o arquivo com as referências incorporadas (`ETRANSMIT` ou `BIND`).
- **`esboca` vê parede onde é piso ou móvel**: informe `--paredes` e `--esp`.

## Modelo
- **"o ponto não está num espaço fechado"**: falta parede ou divisa, ou o ponto caiu dentro da alvenaria.
- **"se sobrepõem"**: dois ambientes no mesmo espaço fechado. Acrescente uma `divisa`.
- **Área não fecha por 5 a 10%**: eixo no lugar da face, ou espessura errada. Rode `sobrepoe`.
- **PARADO: casa.json mudou depois de aprovado**: a trava está fazendo o papel dela. Desfaça, ou `trava --autoriza "motivo e quem autorizou"`.
- **`circulacao` falha**: móvel na passagem (o `valida` diz qual: "os moveis nao deixam ir de X ate Y; sem Z da para passar"), falta espaço no pé da escada, vazio cobrindo a chegada ou soleira com mais de 50 cm.

## Blender e luz
- **`ModuleNotFoundError: mathutils`**: importe `bpy` antes.
- **Instalação do `bpy` falha**: é um pacote por versão de Python (3.13) e por sistema. Não existe para Mac com chip Intel nem Linux ARM.
- **Memória cheia (8 GB)**: feche navegadores durante `luz`; nunca rode dois cálculos juntos.
- **Paredes manchadas**: é o rascunho. Some no `final`.
- **Mac dormiu no meio**: `luz --continua` com a mesma qualidade. Use `caffeinate -i`.

## Site
- **Tela vazia ao abrir `index.html`**: precisa de servidor. Use `abrir.command`.
- **Visita antiga depois de mudar**: rode `web`; `estado` mostra o que ficou para trás.
- **`basisu` não encontrado**: `prepara_ambiente.sh <projeto> --so basisu`.
- **Teste de tour falha no áudio**: o Mac suspendeu o som. Rode com `caffeinate -d`.
- **Teste acusa lentidão**: outra tarefa usava a placa de vídeo. Repita sozinho.
- **Áudio M4A mudo no teste**: o Chromium de teste pode não ter AAC. Use MP3 ou WAV.

## Provedores
- **ElevenLabs 402 ou `paid_plan_required`**: voz da biblioteca no plano gratuito. Use uma voz padrão.
- **ElevenLabs corta a fala**: texto longo demais. Divida a parada.
- **Poly Haven devolve erro**: a API exige identificação do cliente. Use uma genérica, sem dado da pessoa, como já faz `baixar.py`.
- **Imagem de IA recusada pela moderação**: tire do prompt palavras ambíguas (`nude tones` vira `beige tones`).

## Terminal
- **zsh**: `"$m:A0"` é lido como modificador; escreva `"${m}:A0"`. Curinga sem resultado é erro: use `find`.
- **`cp -cR`** (clone instantâneo) só existe no macOS com APFS; o script cai para a cópia normal.
- **`.venv` movida de pasta**: `python` funciona, mas atalhos como `.venv/bin/cmake` apontam para o lugar antigo.
