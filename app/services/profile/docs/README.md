# Perfil do GitHub

O `README.md` da raiz é a página de perfil do GitHub. É gerado a partir do `content.json` e não se edita à mão.

## Arquitetura

```mermaid
flowchart BT
    content[resources/content.json] --> profile_content
    logos[resources/logos/*.svg] --> profile_content
    profile_content --> skills_graph
    profile_content --> render_cards
    svg_style --> render_cards
    svg_style --> render_skills
    skills_graph --> render_skills
    skills_graph --> render_readme
    profile_content --> render_readme
    render_cards --> render_profile
    render_skills --> render_profile
    render_readme --> render_profile
    render_profile --> out[README.md e assets/light, assets/dark]
```

- `profile_content.py` lê e valida o JSON: só links `https`, ids seguros para nomes de ficheiro e logótipos existentes.
- `skills_graph.py` calcula o grafo de skills e o corte em células de 54 px.
- `render_cards.py`, `render_skills.py` e `render_readme.py` escrevem cada um a sua parte.
- `render_profile.py` só os chama por ordem.
- O hook `.githooks/pre-commit` corre o `render_profile.py` antes de cada commit e adiciona o resultado ao commit. Só corre se o commit mexer nas fontes (`triggers`). Desliga-se em `hooks.readme` do `automation.config.yml`; instala-se com `git config core.hooksPath .githooks`.

Os scripts vivem em `app/tooling/scripts/`. Cada imagem existe em `assets/light/` e `assets/dark/` com o mesmo caminho, e o GitHub escolhe pelo tema.

## Requisitos

- Python 3.11 ou mais recente, com PyYAML (só para o `automation_config.py` e os testes).
- `rsvg-convert` (librsvg) e `magick` (ImageMagick), para medir os logótipos do grafo de skills.

## Configuração

O `content.json` tem quatro chaves:

- `links`: os links com nome, usados pelos botões e pelos banners.
- `skills`: os grupos do grafo. Cada grupo tem `title`, `centre` (`[x, y]` num painel de 1000 × 594) e `items`.
- `repos`: os cards de "Repos I've Touched", pela ordem em que aparecem.
- `blocks`: a ordem das secções do README.

Os interruptores dos workflows estão no `automation.config.yml` da raiz.

## Operação

Gera tudo depois de editar o `content.json`:

```sh
python3 app/tooling/scripts/render_profile.py
python3 -m unittest discover -s app/tooling/tests -t app/tooling/tests
```

Para adicionar um card, junta um objeto a `repos` com `id`, `title`, `description` (1 ou 2 linhas), `stack` e `link`. Para o tirar, apaga o objeto. O script apaga o SVG do card.

Para adicionar uma skill, junta `{"name", "logo", "link"}` aos `items` de um grupo. O `logo` é o nome de um ficheiro em `resources/logos/`, sem extensão. Um logótipo novo entra primeiro nessa pasta.

O workflow `graph` gera o gráfico 3D de contribuições todos os dias, às 18:00 UTC. O job `commit` empurra com a deploy key `GRAPH_DEPLOY_KEY`, porque o ruleset `protect-main` só deixa o admin e as deploy keys escrever no `main` sem PR. Para trocar a chave, cria uma nova com escrita, atualiza o segredo e apaga a antiga. O workflow `readme` falha se o `README.md` não corresponder ao `content.json`.

Os rulesets do GitHub vivem em `.github/rulesets/<nome>.json`, no formato de exportação do GitHub. Depois de editar um, aplica-o:

```sh
id=$(gh api repos/CarlossOliveira/CarlossOliveira/rulesets --jq '.[] | select(.name=="protect-main") | .id')
gh api -X PUT "repos/CarlossOliveira/CarlossOliveira/rulesets/$id" --input .github/rulesets/protect-main.json
```

## Troubleshooting

- "nós demasiado juntos" ou "sai da grelha": afasta o `centre` do grupo dos outros, ou aproxima-o do meio do painel.
- "sem lugar para o título": o grupo ficou grande demais para o espaço livre. Move o `centre` ou tira skills.

## Limites conhecidos

- O CI só confirma o `README.md`. Não volta a desenhar os SVG, porque precisaria do librsvg e do ImageMagick.
- Adicionar ou tirar uma skill muda a posição dos nós desse grupo e dos grupos seguintes, porque todos partilham a mesma semente.
- Os textos dentro dos painéis (hero, about, contact) e dos botões ainda são SVG fixos, sem gerador no repo.
