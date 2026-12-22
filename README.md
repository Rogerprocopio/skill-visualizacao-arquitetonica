# Visualização arquitetônica

Skill para o [Claude Code](https://claude.com/claude-code) que transforma um projeto do AutoCAD (DWG ou DXF) em uma apresentação imobiliária digital.

1. **Análise do projeto**: lê plantas, medidas, paredes e vãos, e lista as dúvidas.
2. **Modelo 3D**: monta casa ou apartamento e compara com as linhas do desenho.
3. **Imagens fotorrealistas**: prepara capturas e pedidos para o Higgsfield ou outro provedor.
4. **Refinamento**: leva materiais, luz, móveis e paisagismo das imagens de volta ao 3D.
5. **Descrição e narração**: escreve os textos e gera o áudio com o provedor de voz escolhido.
6. **Entrega**: reúne visita 3D para navegador, imagens, textos, áudio e projeto web pronto para plataformas como a Vercel. A publicação não faz parte da skill.

## Instalar

```sh
git clone https://github.com/Rogerprocopio/skill-visualizacao-arquitetonica.git ~/.claude/skills/visualizacao-arquitetonica
```

Abra o Claude Code e diga, por exemplo: "tenho esta planta em DWG, quero uma apresentação completa". Ou digite `/visualizacao-arquitetonica`.

## Requisitos

- Node.js, [uv](https://docs.astral.sh/uv/), Git e um compilador C++ (no macOS, `xcode-select --install`). O restante é instalado dentro de cada projeto.
- LibreDWG (`dwg2dxf`) para abrir DWG. Arquivos DXF não precisam dele.
- Contas próprias nos provedores de imagem e de voz, que podem cobrar pelo uso.

## Estado

Testada em macOS com chip Apple, com três imóveis fictícios. Ainda sem teste em Windows, Linux, Firefox, Safari e celular físico. Nesta versão, a geração paga de imagens e de voz também não foi testada de ponta a ponta.

## Cuidado com dados pessoais

Desenhos costumam trazer nome, CPF e endereço no carimbo. Não publique DWG, DXF nem a pasta `dados/` dos seus projetos. A planta em `evals/` é fictícia, com dados inventados.

## Licença

[MIT](LICENSE): use, copie, altere e distribua livremente, inclusive para fins comerciais, mantendo o aviso de licença.

Componentes de terceiros têm licença própria:

- Basis Universal, incluído em `assets/kit/web/public/basis/`: [Apache 2.0](assets/kit/web/public/basis/LICENSE.txt).
- Baixados na instalação: texturas e modelos do Poly Haven (CC0); automóvel adaptado de "Car Concept", © Khronos Group e Darmstadt Graphics Group (CC BY 4.0, exige crédito); dependências do Python e do npm.
