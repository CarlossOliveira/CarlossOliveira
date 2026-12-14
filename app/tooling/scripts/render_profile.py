"""Gera o perfil a partir do content.json: cards, células do grafo de skills e README.md.

Uso:
    python3 render_profile.py           reescreve os cards, as células das skills e o README.md
    python3 render_profile.py --check   sai com código 1 se o README.md não corresponde ao content.json
"""
import sys

from profile_content import ASSETS_PATH, LOGOS_PATH, README_PATH, load_content
from render_cards import render_cards
from render_readme import render_readme
from render_skills import render_skills
from skills_graph import build_graph


def main(args: list[str]) -> int:
    content = load_content()
    graph = build_graph(content.clusters)
    if args == ["--check"]:
        expected = render_readme(content, graph, ASSETS_PATH)
        if README_PATH.read_text(encoding="utf-8") != expected:
            print("README.md desatualizado: corre python3 app/tooling/scripts/render_profile.py", file=sys.stderr)
            return 1
        return 0
    if args:
        print("uso: render_profile.py [--check]", file=sys.stderr)
        return 2
    render_cards(content, ASSETS_PATH, LOGOS_PATH)
    render_skills(graph, ASSETS_PATH, LOGOS_PATH)
    README_PATH.write_text(render_readme(content, graph, ASSETS_PATH), encoding="utf-8")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (ValueError, KeyError, OSError) as error:
        print(f"content.json inválido: {error}", file=sys.stderr)
        sys.exit(1)
