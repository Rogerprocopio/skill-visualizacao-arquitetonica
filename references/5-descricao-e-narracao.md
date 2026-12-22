# Etapa 5: descrição e narração

## Textos

`fluxo.py descricao` levanta os fatos (`docs/fatos.md`) e escreve um rascunho em `projeto/apresentacao.json`. Reescreva e rode de novo: ele gera `docs/descricao.md` e confere.

| Campo | Onde aparece | Medida |
|---|---|---|
| `nome`, `sobre` | título da página e abertura | curto |
| `resumo` | abertura e primeira parada | 1 frase |
| `meta` | resultado de busca e prévia do link | até 160 caracteres |
| `texto` | ficha do imóvel e descrição | 2 a 5 parágrafos |
| `diferenciais` | ficha | 3 a 6 itens |
| `ficha` | tabela de números | só o que o modelo comprova |
| `ambientes` | legenda de cada cômodo | 1 ou 2 frases |
| `tour[]` | paradas do tour: `titulo`, `texto` (na tela), `fala` (narrada), `hora`, `amb` ou `fora` | `fala` de 80 a 250 caracteres |
| `locucao` | versão corrida, para vídeo ou anúncio | opcional |
| `voz` | provedor e ajustes da narração | veja abaixo |

**Como escrever.** Comece pelo que se vive no espaço, não pela lista de medidas. Uma ideia por frase. Mostre em vez de elogiar: "a porta de três metros e sessenta abre a sala inteira para o deck" diz mais que "ambiente amplo e sofisticado". Varie o começo das falas; se três seguidas abrem com "Na...", reescreva.

**O que não entra**: preço, endereço, vista, bairro, vagas, prazo, marca, conforto térmico, valorização. Nada disso está no desenho. Se a pessoa quiser, ela informa, e fica anotado que veio dela. Móveis e acabamentos são ambientação: a descrição final já traz essa ressalva; mantenha.

**Para o ouvido**: em `fala`, escreva números por extenso ("quarenta e cinco metros quadrados"), sem siglas nem símbolos. A tela pode dizer 45,68 m²; a voz arredonda.

`--confere` aponta número que não bate, promessa sem base e fala longa. O tour sugerido: abertura na fachada, implantação do alto, área social, área íntima, área externa e encerramento ao anoitecer. De 8 a 12 paradas, em 2 a 4 minutos.

## Voz

```json
"voz": {"provedor": "elevenlabs", "id": "nPczCjzI2devNBz1zQrb", "nome": "Brian", "modelo": "eleven_v4",
        "ajustes": {"stability": 0.55, "similarity_boost": 0.8, "style": 0}, "plano": "gratuito", "credito": "Narração: elevenlabs.io"}
```

| Provedor | Quando | O que precisa |
|---|---|---|
| `say` | rascunho grátis no Mac, para acertar o ritmo. Marca a narração como provisória e a entrega acusa | nada |
| `elevenlabs` | definitiva, pela API | `ELEVENLABS_API_KEY` no ambiente. Peça que a pessoa a configure; nunca escreva a chave em arquivo nem na conversa |
| `composio` | definitiva, pela conta conectada no Composio | `composio link elevenlabs` |
| `arquivos` | qualquer outro serviço ou locutor de verdade | `web/narracao/<id da parada>.mp3` ou `.wav` |

O Higgsfield também gera voz (`list_voices`, `estimate_audio_cost`, `generate_audio`): baixe os áudios e use `arquivos`.

Antes de gastar: `narra --ver` mostra os caracteres novos. Gere **uma** fala, faça a pessoa ouvir e só então o resto. O kit só refaz a fala que mudou.

**Plano gratuito da ElevenLabs** (confira as regras atuais): sem uso comercial, exige crédito a "elevenlabs.io" no título ou na página, 10 mil caracteres por mês, e as vozes da biblioteca da comunidade respondem erro 402. Deixe `"plano": "gratuito"` para o crédito aparecer no site. Material de venda de imóvel é uso comercial: avise que precisa de plano pago, sem comprar nada por conta própria.

Não clone a voz de ninguém sem autorização expressa da pessoa dona da voz.

Saem: `web/public/voz/` (falas do tour) e `narracao/` (áudio completo, legenda SRT e roteiro). Depois, `fluxo.py web`. Ouça ao menos o começo, um trecho com número e o fim; `testa --tour` confere que cada fala toca até o final, mas não ouve pronúncia.
