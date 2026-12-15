"""Gera o HTML do README.md a partir do content.json e da grelha do grafo de skills."""
from pathlib import Path
from typing import Any

from profile_content import Content, more_card
from skills_graph import CELL, GRID_COLS, GRID_ROWS, Graph, cell_elements, cell_owner

ASSETS_URL = "app/services/profile/resources/assets"
NOTICE = "<!-- Gerado por app/tooling/scripts/render_profile.py a partir do content.json. Não editar à mão. -->"
SKILL_WIDTH = f'width="{CELL / 10:g}%" align="top"'
REPO_WIDTH = 'width="46.6%" align="top"'
REPOS_PER_ROW = 2

Block = dict[str, Any]


class Page:
    """Resolve links e imagens do content.json e regista quais links foram usados."""

    def __init__(self, content: Content, assets_path: Path) -> None:
        self.content = content
        self.assets_path = assets_path
        self.used_links: set[str] = set()

    def link(self, key: str) -> str:
        if key not in self.content.links:
            raise ValueError(f"link desconhecido: {key}")
        self.used_links.add(key)
        return self.content.links[key]

    def asset(self, relative: str) -> str:
        if not (self.assets_path / relative).is_file():
            raise ValueError(f"imagem inexistente: assets/{relative}")
        return f"{ASSETS_URL}/{relative}"

    def check_all_used(self) -> None:
        unused = sorted(set(self.content.links) - self.used_links)
        if unused:
            raise ValueError(f"links sem uso no content.json: {', '.join(unused)}")


def escape(text: str) -> str:
    return text.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")


def picture(page: Page, image: str, alt: str, size: str) -> str:
    """Cada imagem existe em light/ e dark/ com o mesmo caminho; o GitHub escolhe pelo tema."""
    return (
        f'<picture><source media="(prefers-color-scheme: dark)" srcset="{page.asset(f"dark/{image}")}"/>'
        f'<img src="{page.asset(f"light/{image}")}" alt="{escape(alt)}" {size}/></picture>'
    )


def linked(url: str | None, html: str, title: str = "") -> str:
    """Sem URL, o <a> fica sem href: não é clicável, mas o title continua a dar o hover."""
    href_attribute = f' href="{escape(url)}"' if url else ""
    title_attribute = f' title="{escape(title)}"' if title else ""
    return f'<a{href_attribute}{title_attribute}>{html}</a>'


def item_picture(page: Page, item: Block, size: str) -> str:
    html = picture(page, item["image"], item["alt"], size)
    if "link" in item:
        return linked(page.link(item["link"]), html)
    return html


def render_banner(page: Page, block: Block, graph: Graph) -> str:
    return item_picture(page, block, 'width="100%"')


def render_buttons(page: Page, block: Block, graph: Graph) -> str:
    buttons: list[str] = []
    for item in block["items"]:
        buttons.append("  " + item_picture(page, item, 'height="36" '))
    return '<p align="center">\n' + "&emsp;\n".join(buttons) + "\n</p>"


def rows_of(cells: list[str], per_row: int) -> list[str]:
    rows: list[str] = []
    start = 0
    while start < len(cells):
        rows.append("".join(cells[start:start + per_row]))
        start += per_row
    return rows


def render_gallery(page: Page, block: Block, graph: Graph) -> str:
    size = f'width="{block["width"]}" align="top"'
    cells: list[str] = []
    for item in block["items"]:
        cells.append(item_picture(page, item, size))
    return '<p align="center">' + "<br>\n".join(rows_of(cells, block["perRow"])) + "</p>"


def render_repos(page: Page, block: Block, graph: Graph) -> str:
    cells: list[str] = []
    for repo in page.content.repos:
        cells.append(linked(repo.link, picture(page, f"cards/{repo.id}.svg", repo.title, REPO_WIDTH)))
    more = more_card(block)
    if more is not None:
        count, link = more
        html = picture(page, "cards/more.svg", f"{count} more repositories", REPO_WIDTH)
        cells.append(linked(link, html) if link else html)
    return '<p align="center">' + "<br>\n".join(rows_of(cells, REPOS_PER_ROW)) + "</p>"


def render_skills(page: Page, block: Block, graph: Graph) -> str:
    """Uma imagem por célula; a célula leva o link do nó mais próximo, para todo o círculo ser clicável."""
    rows: list[str] = []
    for row in range(GRID_ROWS):
        cells: list[str] = []
        for column in range(GRID_COLS):
            owner = cell_owner(graph, row, column)
            image = f"skills/{row}-{column}.svg" if cell_elements(graph, row, column) else "skills/blank.svg"
            html = picture(page, image, owner.name if owner else "", SKILL_WIDTH)
            cells.append(linked(owner.link, html, owner.name) if owner else html)
        rows.append("".join(cells))
    return '<p align="center">' + "<br>".join(rows) + "</p>"


RENDERERS = {
    "banner": render_banner,
    "buttons": render_buttons,
    "gallery": render_gallery,
    "repos": render_repos,
    "skills": render_skills,
}


def attach_heading(heading: str, section: str) -> str:
    """Põe o título no parágrafo do conteúdo; o espaço entre os dois fica só no SVG do título.

    Em parágrafos separados, o GitHub junta uma margem fixa de 16 px que estraga a proporção em ecrãs estreitos.
    """
    opening = '<p align="center">'
    if section.startswith(opening):
        return f"{opening}{heading}<br>{section[len(opening):]}"
    return f"{heading}<br>\n{section}"


def render_readme(content: Content, graph: Graph, assets_path: Path) -> str:
    page = Page(content, assets_path)
    parts: list[str] = []
    heading: str | None = None
    for block in content.blocks:
        html = RENDERERS[block["type"]](page, block, graph)
        if block["type"] == "banner" and block["image"].startswith("headings/"):
            heading = html
            continue
        if heading is not None:
            html = attach_heading(heading, html)
            heading = None
        parts.append(html)
    if heading is not None:
        raise ValueError("blocks: o último título não tem conteúdo a seguir")
    page.check_all_used()
    parts.append(NOTICE)
    return "\n\n".join(parts) + "\n"
