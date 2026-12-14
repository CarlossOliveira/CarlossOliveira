"""Redesenha só as barras do gráfico de contribuições, sem métricas nem fundo, para assentar no tema do GitHub.

Lê o SVG isométrico da ferramenta, recupera a grelha (semana, dia, nível, altura)
e volta a desenhá-la numa projeção oblíqua: semanas na horizontal, dias em
profundidade. Reutiliza as cores das classes `cont-*` do próprio SVG.

Uso: python3 graph_only.py ficheiro.svg [ficheiro.svg ...]
"""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

SVG_NS = "http://www.w3.org/2000/svg"
CELL = 15.0  # largura de uma semana (cubo + folga)
GAP = 1.6  # folga entre semanas, mostra a grelha
DEPTH_DX = 8.0  # deslocamento horizontal de cada dia para trás
DEPTH_DY = 7.0  # deslocamento vertical de cada dia para trás
DEPTH_FILL = 0.82  # fração da profundidade ocupada pelo cubo, o resto é folga
HEIGHT_SCALE = 0.85  # altura desenhada = altura da ferramenta x isto
MIN_HEIGHT = 2.5
MARGIN = 10.0
DAYS = 7
DAY_STEP_Y = 11.55  # passo vertical entre cubos na grelha da ferramenta
SIDE_SCALE = 1.15  # escala vertical que a ferramenta aplica às faces laterais

Cube = tuple[int, int, int, float]  # semana, dia, nível, altura


def tag_name(element: ET.Element) -> str:
    return element.tag.split("}")[-1]


def read_cubes(cubes: ET.Element) -> list[Cube]:
    raw: list[tuple[float, float, int, float]] = []
    for cube in cubes:
        match = re.match(r"translate\((-?[\d.]+)[ ,]+(-?[\d.]+)\)", cube.get("transform", ""))
        rects = [child for child in cube if tag_name(child) == "rect"]
        if match is None or len(rects) < 2:
            continue
        level = re.search(r"cont-top-(\d+)", rects[0].get("class", ""))
        if level is None:
            continue
        height = float(rects[1].get("height", "0"))
        base = (float(match.group(2)) + SIDE_SCALE * height) / DAY_STEP_Y
        raw.append((float(match.group(1)) / 20.0, base, int(level.group(1)), height))
    if not raw:
        raise ValueError("nenhum cubo encontrado")
    first_a, first_b = raw[0][0], round(raw[0][1])
    placed: list[tuple[int, int, int, float]] = []
    for a, base, level, height in raw:
        week2 = (a - first_a) + (round(base) - first_b)
        day2 = (round(base) - first_b) - (a - first_a)
        placed.append((int(week2) // 2, int(day2) // 2, level, height))
    min_week = min(item[0] for item in placed)
    min_day = min(item[1] for item in placed)
    return [(w - min_week, d - min_day, level, height) for w, d, level, height in placed]


def render(cubes: list[Cube], style: str) -> str:
    weeks = max(item[0] for item in cubes) + 1
    last_day = DAYS - 1
    parts: list[str] = []
    top_edge = 0.0
    for week in range(weeks):
        column: list[str] = []
        for day in range(DAYS):
            for w, d, level, height in cubes:
                if w != week or d != day:
                    continue
                elevation = max(height * HEIGHT_SCALE, MIN_HEIGHT)
                x = week * CELL + (last_day - day) * DEPTH_DX
                y = day * DEPTH_DY
                top_edge = max(top_edge, elevation - y)
                width = CELL - GAP
                dx = DEPTH_DX * DEPTH_FILL
                dy = DEPTH_DY * DEPTH_FILL
                front = f'<rect x="{x:.1f}" y="{y - elevation:.1f}" width="{width}" height="{elevation:.1f}" class="cont-left-{level}"/>'
                side = (
                    f'<polygon points="{x + width:.1f},{y - elevation:.1f} {x + width + dx:.1f},{y - elevation - dy:.1f} '
                    f'{x + width + dx:.1f},{y - dy:.1f} {x + width:.1f},{y:.1f}" class="cont-right-{level}"/>'
                )
                top = (
                    f'<polygon points="{x:.1f},{y - elevation:.1f} {x + width:.1f},{y - elevation:.1f} '
                    f'{x + width + dx:.1f},{y - elevation - dy:.1f} {x + dx:.1f},{y - elevation - dy:.1f}" class="cont-top-{level}"/>'
                )
                column.append(front + side + top)
        parts.append(f'<g class="wk" style="animation-delay:{week * 0.025:.3f}s">{"".join(column)}</g>')
    width = weeks * CELL + last_day * DEPTH_DX + DEPTH_DX
    height = top_edge + last_day * DEPTH_DY + DEPTH_DY
    box = f"{-MARGIN:.0f} {-top_edge - DEPTH_DY - MARGIN:.1f} {width + 2 * MARGIN:.0f} {height + 2 * MARGIN:.1f}"
    motion = (
        ".wk{opacity:0;animation:wk .7s cubic-bezier(.2,.7,.2,1) forwards}"
        "@keyframes wk{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:translateY(0)}}"
        "@media (prefers-reduced-motion:reduce){.wk{animation:none;opacity:1}}"
    )
    return (
        f'<svg xmlns="{SVG_NS}" viewBox="{box}" role="img" aria-label="3D view of my GitHub contributions">'
        f"<style>{style}{motion}</style>{''.join(parts)}</svg>"
    )


def solid_edges(style: str) -> str:
    """Dá a cada face um traço da própria cor, para não aparecerem fios entre faces."""
    return re.sub(r"(\.cont-(?:top|left|right)-\d+ \{ fill: ([^;]+);) \}", r"\1 stroke: \2; stroke-width: .3; }", style)


def convert(path: Path) -> None:
    ET.register_namespace("", SVG_NS)
    root = ET.parse(path).getroot()
    children = list(root)
    styles = [child for child in children if tag_name(child) == "style"]
    groups = [child for child in children if tag_name(child) == "g"]
    if not styles or not groups:
        raise ValueError(f"{path}: estilo ou grupo dos cubos não encontrado")
    svg = render(read_cubes(groups[0]), solid_edges(styles[0].text or ""))
    path.write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    for argument in sys.argv[1:]:
        convert(Path(argument))
