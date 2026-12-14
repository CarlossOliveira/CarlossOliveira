"""Desenha as células SVG (claro e escuro) do grafo de skills; a geometria vem do skills_graph.py.

Precisa do `rsvg-convert` (librsvg) e do `magick` (ImageMagick) para medir a caixa justa de cada logótipo.
"""
import re
import shutil
import subprocess
from pathlib import Path

from skills_graph import CELL, GRID_COLS, GRID_ROWS, NODE_RADIUS, PANEL_HEIGHT, STEPS, Element, Graph, cell_box, cell_elements, cell_owner, link_ends, position
from svg_style import FONT_CSS, SIZE_SMALL, THEMES, svg, text

LOGO_SIZE = 21  # maior lado do desenho de cada logótipo, igual para todos
PERIOD = 24  # segundos por ciclo de deriva
TIMING = f'dur="{PERIOD}s" repeatCount="indefinite"'
RENDER_WIDTH = 800


def tight_box(source: Path) -> tuple[float, float, float, float]:
    """Caixa justa do desenho (x, y, largura, altura) no viewBox, medida na imagem renderizada."""
    view = [float(value) for value in source.read_text(encoding="utf-8").split('viewBox="')[1].split('"')[0].split()]
    png = subprocess.run(["rsvg-convert", "-w", str(RENDER_WIDTH), str(source)], check=True, capture_output=True).stdout
    info = subprocess.run(["magick", "png:-", "-format", "%@", "info:"], input=png, check=True, capture_output=True).stdout.decode()
    match = re.match(r"(\d+)x(\d+)\+(\d+)\+(\d+)", info.strip())
    if match is None:
        raise ValueError(f"{source.name}: não consegui medir o desenho")
    width, height, left, top = (float(value) for value in match.groups())
    scale = RENDER_WIDTH / view[2]
    return view[0] + left / scale, view[1] + top / scale, width / scale, height / scale


def logo(source: Path, size: float) -> str:
    """Centra o logótipo na origem, na cor do texto; o maior lado do desenho mede `size`."""
    content = source.read_text(encoding="utf-8")
    view = [float(value) for value in content.split('viewBox="')[1].split('"')[0].split()]
    left, top, width, height = tight_box(source)
    inner = content[content.index(">", content.index("<svg")) + 1:content.rindex("</svg>")]
    scale = size / max(width, height)
    x = -(left + width / 2) * scale
    y = -(top + height / 2) * scale
    clip = ""
    if source.stem == "liteLLM":  # o desenho tem uma moldura que só o viewBox do ficheiro corta
        clip = f' clip-path="url(#clip-{source.stem})"'
        inner = f'<clipPath id="clip-{source.stem}"><rect x="{view[0]}" y="{view[1]}" width="{view[2]}" height="{view[3]}"/></clipPath>' + inner
    return f'<g transform="translate({x:.2f} {y:.2f}) scale({scale:.5f})"{clip}>' + inner.replace('fill="#000"', 'fill="var(--ink)"') + "</g>"


def joined(values: list[float]) -> str:
    return ";".join(f"{value:.1f}" for value in values)


def link_svg(graph: Graph, index: int) -> str:
    first, second = graph.links[index]
    x1: list[float] = []
    y1: list[float] = []
    x2: list[float] = []
    y2: list[float] = []
    for step in range(STEPS + 1):
        ax, ay, bx, by = link_ends(graph.nodes, first, second, step)
        x1.append(ax)
        y1.append(ay)
        x2.append(bx)
        y2.append(by)
    return (
        f'<line x1="{x1[0]:.1f}" y1="{y1[0]:.1f}" x2="{x2[0]:.1f}" y2="{y2[0]:.1f}" stroke="var(--ink)" stroke-opacity=".32" stroke-width="1">'
        f'<animate attributeName="x1" values="{joined(x1)}" {TIMING}/><animate attributeName="y1" values="{joined(y1)}" {TIMING}/>'
        f'<animate attributeName="x2" values="{joined(x2)}" {TIMING}/><animate attributeName="y2" values="{joined(y2)}" {TIMING}/></line>'
    )


def track(graph: Graph, index: int) -> str:
    points: list[str] = []
    for step in range(STEPS + 1):
        x, y = position(graph.nodes[index], step)
        points.append(f"{x:.1f} {y:.1f}")
    return ";".join(points)


def hole_svg(graph: Graph, index: int) -> str:
    return f'<circle r="{NODE_RADIUS}" fill="#000"><animateTransform attributeName="transform" type="translate" values="{track(graph, index)}" {TIMING}/></circle>'


def node_svg(graph: Graph, index: int, logos: dict[str, str]) -> str:
    x, y = position(graph.nodes[index], 0)
    return (
        f'<g transform="translate({x:.1f} {y:.1f})"><animateTransform attributeName="transform" type="translate" values="{track(graph, index)}" {TIMING}/>'
        f'<circle r="{NODE_RADIUS}" fill="none" stroke="var(--ink)" stroke-opacity=".4" stroke-width="1"/>' + logos[graph.nodes[index].logo] + "</g>"
    )


def title_svg(graph: Graph, cluster: int) -> str:
    x, y = graph.title_at[cluster]
    return text(x, y, SIZE_SMALL, "muted", graph.titles[cluster], 700, 'letter-spacing="2.5"')


def cell_body(graph: Graph, inside: list[Element], logos: dict[str, str]) -> str:
    """Os círculos abrem buracos na máscara, para as ligações não passarem por baixo dos logótipos."""
    holes = ""
    lines = ""
    front = ""
    for element in inside:
        if element.kind == "hole":
            holes += hole_svg(graph, element.ref)
        elif element.kind == "link":
            lines += link_svg(graph, element.ref)
        elif element.kind == "node":
            front += node_svg(graph, element.ref, logos)
        else:
            front += title_svg(graph, element.ref)
    return (
        f'<mask id="holes" maskUnits="userSpaceOnUse" x="0" y="0" width="1000" height="{PANEL_HEIGHT}"><rect width="1000" height="{PANEL_HEIGHT}" fill="#fff"/>{holes}</mask>'
        f'<g mask="url(#holes)">{lines}</g>{front}'
    )


def render_skills(graph: Graph, assets_path: Path, logos_path: Path) -> None:
    """Reescreve a pasta skills/ de cada tema: uma célula por posição da grelha que tem desenho, mais a célula vazia."""
    if shutil.which("rsvg-convert") is None or shutil.which("magick") is None:
        raise ValueError("faltam o rsvg-convert (librsvg) e o magick (ImageMagick)")
    logos: dict[str, str] = {}
    for node in graph.nodes:
        if node.logo not in logos:
            logos[node.logo] = logo(logos_path / f"{node.logo}.svg", LOGO_SIZE)
    for theme, palette in THEMES.items():
        folder = assets_path / theme / "skills"
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob("*.svg"):
            old.unlink()
        (folder / "blank.svg").write_text(svg(CELL, CELL, "", FONT_CSS, "", palette), encoding="utf-8")
        for row in range(GRID_ROWS):
            for column in range(GRID_COLS):
                inside = cell_elements(graph, row, column)
                if not inside:
                    continue
                left, top = cell_box(row, column)
                owner = cell_owner(graph, row, column)
                body = f'<g transform="translate({-left} {-top})">{cell_body(graph, inside, logos)}</g>'
                label = owner.name if owner else ""
                (folder / f"{row}-{column}.svg").write_text(svg(CELL, CELL, label, FONT_CSS, body, palette), encoding="utf-8")
