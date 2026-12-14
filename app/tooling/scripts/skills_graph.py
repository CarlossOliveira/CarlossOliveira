"""Geometria do grafo de skills: posição e deriva dos nós, ligações, títulos e o corte em células.

O GitHub só deixa ligar uma imagem inteira. Por isso a constelação é cortada em células iguais, cada uma ligada
ao nó mais próximo. Só faz contas: o SVG é do render_skills.py e o HTML do render_readme.py.
"""
import math
import random
from dataclasses import dataclass

from profile_content import Cluster
from svg_style import SIZE_SMALL

CELL = 54  # lado de cada célula quadrada, em px
GRID_COLS = 16
GRID_ROWS = 11
GRID_X = (1000 - GRID_COLS * CELL) // 2
PANEL_HEIGHT = GRID_ROWS * CELL
SPIRAL_SCALE = 38.0  # raio do ponto k da espiral de Fibonacci: SPIRAL_SCALE * sqrt(k + 0.5)
GOLDEN_ANGLE = math.pi * (3 - math.sqrt(5))
NODE_RADIUS = 22.0
STEPS = 24  # amostras por ciclo de deriva; as frequências são inteiras, por isso o ciclo fecha
SEED = 5
TITLE_SIZE = SIZE_SMALL
TITLE_SPACING = 2.5


@dataclass(frozen=True)
class Node:
    cluster: int
    name: str
    logo: str
    link: str | None
    x: float
    y: float
    fx: int
    fy: int
    px: float
    py: float


@dataclass(frozen=True)
class Element:
    """Uma peça desenhada e a caixa que ocupa ao longo da deriva; `ref` é o índice do nó, da ligação ou do grupo."""

    kind: str  # "link", "hole", "node" ou "title"
    ref: int
    x0: float
    x1: float
    y0: float
    y1: float


@dataclass(frozen=True)
class Graph:
    titles: list[str]
    nodes: list[Node]
    links: list[tuple[int, int]]
    title_at: dict[int, tuple[float, float]]
    elements: list[Element]


def title_width(title: str) -> float:
    return len(title) * (TITLE_SIZE * 0.6 + TITLE_SPACING)


def build_nodes(clusters: list[Cluster]) -> list[Node]:
    """Cada grupo segue uma espiral de Fibonacci (ângulo de ouro), como as sementes de um girassol."""
    generator = random.Random(SEED)
    nodes: list[Node] = []
    for cluster_index, cluster in enumerate(clusters):
        shuffled = list(cluster.items)
        generator.shuffle(shuffled)
        turn = generator.uniform(0, 2 * math.pi)
        cx, cy = cluster.centre
        for k, skill in enumerate(shuffled):
            radius = SPIRAL_SCALE * math.sqrt(k + 0.5)
            angle = turn + k * GOLDEN_ANGLE
            index = len(nodes)
            nodes.append(
                Node(
                    cluster_index, skill.name, skill.logo, skill.link,
                    cx + radius * math.cos(angle), cy + radius * math.sin(angle),
                    1 + index % 2, 1 + (index // 2) % 2, index * 1.7 % 6.28, index * 2.3 % 6.28,
                )
            )
    return nodes


def position(node: Node, step: int) -> tuple[float, float]:
    t = step / STEPS
    return node.x + 3 * math.sin(2 * math.pi * node.fx * t + node.px), node.y + 3 * math.sin(2 * math.pi * node.fy * t + node.py)


def distance(a: Node, b: Node) -> float:
    return math.hypot(a.x - b.x, a.y - b.y)


def build_links(nodes: list[Node]) -> list[tuple[int, int]]:
    """Cada nó liga-se aos 3 vizinhos mais próximos do seu grupo, e uma árvore mínima garante cada grupo ligado."""
    links: set[tuple[int, int]] = set()
    for index, node in enumerate(nodes):
        same: list[tuple[float, int]] = []
        for other_index, other in enumerate(nodes):
            if other_index != index and other.cluster == node.cluster:
                same.append((distance(node, other), other_index))
        for _, other_index in sorted(same)[:3]:
            links.add((min(index, other_index), max(index, other_index)))
    for cluster in sorted({node.cluster for node in nodes}):
        members = [index for index, node in enumerate(nodes) if node.cluster == cluster]
        joined = {members[0]}
        while len(joined) < len(members):
            candidates: list[tuple[float, int, int]] = []
            for inside in joined:
                for outside in members:
                    if outside not in joined:
                        candidates.append((distance(nodes[inside], nodes[outside]), inside, outside))
            _, inside, outside = min(candidates)
            links.add((min(inside, outside), max(inside, outside)))
            joined.add(outside)
    return sorted(links)


def rect_gap(px: float, py: float, left: float, top: float, right: float, bottom: float) -> float:
    return math.hypot(max(left - px, 0, px - right), max(top - py, 0, py - bottom))


def link_points(nodes: list[Node], links: list[tuple[int, int]]) -> list[tuple[float, float]]:
    points: list[tuple[float, float]] = []
    for first, second in links:
        for step in range(21):
            t = step / 20
            points.append((nodes[first].x * (1 - t) + nodes[second].x * t, nodes[first].y * (1 - t) + nodes[second].y * t))
    return points


def overlaps_taken(box: tuple[float, float, float, float], taken: list[tuple[float, float, float, float]]) -> bool:
    for other in taken:
        if box[0] < other[2] + 48 and box[2] > other[0] - 48 and box[1] < other[3] + 36 and box[3] > other[1] - 36:
            return True
    return False


def place_titles(titles: list[str], nodes: list[Node], links: list[tuple[int, int]]) -> dict[int, tuple[float, float]]:
    """Põe cada título no sítio livre mais próximo do grupo: a 18 px dos círculos, a 12 px das linhas, sem cruzar células."""
    points = link_points(nodes, links)
    chosen: dict[int, tuple[float, float]] = {}
    taken: list[tuple[float, float, float, float]] = []
    for cluster, title in enumerate(titles):
        width = title_width(title)
        own = [node for node in nodes if node.cluster == cluster]
        centre_x = sum(node.x for node in own) / len(own)
        lowest = max(node.y for node in own)
        best: tuple[float, int, int, tuple[float, float, float, float]] | None = None
        for y in range(18, PANEL_HEIGHT - 4, 4):
            if (y - 12) // CELL != (y + 4) // CELL:
                continue
            for x in range(GRID_X + 30, int(950 - width), 4):
                box = (x, y - 10, x + width, y + 3)
                gaps = sorted((rect_gap(node.x, node.y, *box) - NODE_RADIUS, node.cluster) for node in nodes)
                if gaps[0][0] < 18 or gaps[0][1] != cluster:
                    continue
                if any(rect_gap(px, py, *box) < 12 for px, py in points):
                    continue
                if overlaps_taken(box, taken):
                    continue
                score = gaps[0][0] + 0.3 * abs(x + width / 2 - centre_x) + 0.15 * (y - lowest) ** 2 / 10
                if best is None or score < best[0]:
                    best = (score, x, y, box)
        if best is None:
            raise ValueError(f"sem lugar para o título {title}: afasta o centro do grupo ou tira skills")
        chosen[cluster] = (best[1], best[2])
        taken.append(best[3])
    return chosen


def link_ends(nodes: list[Node], first: int, second: int, step: int) -> tuple[float, float, float, float]:
    """As pontas de uma ligação param na borda dos círculos, não no centro."""
    ax, ay = position(nodes[first], step)
    bx, by = position(nodes[second], step)
    length = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / length, (by - ay) / length
    return ax + ux * NODE_RADIUS, ay + uy * NODE_RADIUS, bx - ux * NODE_RADIUS, by - uy * NODE_RADIUS


def build_elements(titles: list[str], nodes: list[Node], links: list[tuple[int, int]], title_at: dict[int, tuple[float, float]]) -> list[Element]:
    elements: list[Element] = []
    for index, (first, second) in enumerate(links):
        xs: list[float] = []
        ys: list[float] = []
        for step in range(STEPS + 1):
            x1, y1, x2, y2 = link_ends(nodes, first, second, step)
            xs += [x1, x2]
            ys += [y1, y2]
        elements.append(Element("link", index, min(xs) - 1, max(xs) + 1, min(ys) - 1, max(ys) + 1))
    for index, node in enumerate(nodes):
        reach = NODE_RADIUS + 8
        elements.append(Element("hole", index, node.x - reach, node.x + reach, node.y - reach, node.y + reach))
        elements.append(Element("node", index, node.x - reach, node.x + reach, node.y - reach, node.y + reach))
    for cluster, (x, y) in title_at.items():
        elements.append(Element("title", cluster, x - 6, x + title_width(titles[cluster]) + 16, y - 12, y + 4))
    return elements


def check_layout(nodes: list[Node]) -> None:
    for node in nodes:
        inside_x = GRID_X + NODE_RADIUS <= node.x <= GRID_X + GRID_COLS * CELL - NODE_RADIUS
        inside_y = NODE_RADIUS <= node.y <= PANEL_HEIGHT - NODE_RADIUS
        if not (inside_x and inside_y):
            raise ValueError(f"o nó {node.name} sai da grelha: aproxima o centro do grupo do meio")
    for index, first in enumerate(nodes):
        for second in nodes[index + 1:]:
            if distance(first, second) < 2 * NODE_RADIUS + 8:
                raise ValueError(f"os nós {first.name} e {second.name} estão demasiado juntos: afasta os centros dos grupos")


def build_graph(clusters: list[Cluster]) -> Graph:
    titles = [cluster.title for cluster in clusters]
    nodes = build_nodes(clusters)
    check_layout(nodes)
    links = build_links(nodes)
    title_at = place_titles(titles, nodes, links)
    return Graph(titles, nodes, links, title_at, build_elements(titles, nodes, links, title_at))


def cell_box(row: int, column: int) -> tuple[float, float]:
    return GRID_X + column * CELL, row * CELL


def cell_elements(graph: Graph, row: int, column: int) -> list[Element]:
    left, top = cell_box(row, column)
    inside: list[Element] = []
    for element in graph.elements:
        if element.x1 > left and element.x0 < left + CELL and element.y1 > top and element.y0 < top + CELL:
            inside.append(element)
    return inside


def cell_owner(graph: Graph, row: int, column: int) -> Node | None:
    """O dono de uma célula é o nó mais próximo do centro entre os que lhe tocam: clicar em qualquer parte do círculo abre-o."""
    left, top = cell_box(row, column)
    best: tuple[float, Node] | None = None
    for node in graph.nodes:
        if rect_gap(node.x, node.y, left, top, left + CELL, top + CELL) < NODE_RADIUS + 3:
            gap = math.hypot(node.x - (left + CELL / 2), node.y - (top + CELL / 2))
            if best is None or gap < best[0]:
                best = (gap, node)
    return best[1] if best else None
