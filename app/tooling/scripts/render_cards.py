"""Desenha um card SVG (claro e escuro) por repositório da lista `repos` do content.json."""
import re
from pathlib import Path

from profile_content import Content, Repo, more_card, repos_block
from svg_style import FONT_CSS, RISE_CSS, SIZE_SMALL, SIZE_TEXT, SIZE_TITLE, THEMES, svg, text

WIDTH = 522
HEIGHT = 200
MARGIN = 16
LEFT = MARGIN + 28
MAX_ICONS = 5  # os restantes logótipos da stack aparecem como "+N"
MAX_LINES = 2
SIZE_MORE = 34  # o "+N" pesa mais que um título para equilibrar com os cards
CHAR = 0.5  # largura média de um carácter, em em, para avisar antes de o texto sair do card


def fits(where: str, content: str, size: float, available: float) -> None:
    if len(content) * size * CHAR > available:
        raise ValueError(f"{where}: texto demasiado largo para o card ({content})")


def logo_path(logos_path: Path, logo: str) -> str:
    """Os logótipos dos cards são de um só caminho, pintado na cor do texto."""
    paths = re.findall(r'<path [^>]*?d="([^"]+)"', (logos_path / f"{logo}.svg").read_text(encoding="utf-8"))
    if len(paths) != 1:
        raise ValueError(f"logos/{logo}.svg: os cards só aceitam logótipos com um único <path>")
    return paths[0]


def card_body(repo: Repo, position: int, logos_path: Path) -> str:
    available = WIDTH - 2 * LEFT
    fits(f"repos.{repo.id}.title", repo.title, SIZE_TITLE, available - 30)
    if not 1 <= len(repo.description) <= MAX_LINES:
        raise ValueError(f"repos.{repo.id}.description: tem de ter 1 a {MAX_LINES} linhas")
    parts = [
        text(LEFT, MARGIN + 52, SIZE_TITLE, "ink", repo.title, 700, 'letter-spacing="-.4"'),
        text(WIDTH - LEFT, MARGIN + 52, SIZE_TITLE, "ink", "↗", 700, 'text-anchor="end"'),
    ]
    for line_index, line in enumerate(repo.description):
        fits(f"repos.{repo.id}.description", line, SIZE_TEXT, available)
        parts.append(text(LEFT, MARGIN + 80 + line_index * 21, SIZE_TEXT, "muted", line))
    for icon_index, logo in enumerate(repo.stack[:MAX_ICONS]):
        parts.append(f'<g transform="translate({LEFT + icon_index * 38} {MARGIN + 122}) scale(0.24)"><path fill="var(--ink)" d="{logo_path(logos_path, logo)}"/></g>')
    extra = len(repo.stack) - MAX_ICONS
    if extra > 0:
        parts.append(text(LEFT + MAX_ICONS * 38, MARGIN + 140, SIZE_SMALL, "muted", f"+{extra}", 700))
    frame = (
        f'<rect x="{MARGIN + .75}" y="{MARGIN + .75}" width="{WIDTH - 2 * MARGIN - 1.5}" height="{HEIGHT - 2 * MARGIN - 1.5}" '
        'rx="16" stroke="var(--faint)" stroke-width="1.5"/>'
    )
    return frame + f'<g class="rise" style="animation-delay:{(position + 1) * 0.1:.2f}s">' + "".join(parts) + "</g>"


def more_body(count: int, position: int) -> str:
    """Só "+N", no tamanho do título de um card e centrado no espaço de um card."""
    title = text(WIDTH / 2, HEIGHT / 2 + SIZE_MORE * 0.35, SIZE_MORE, "ink", f"+{count}", 700, 'letter-spacing="-.4" text-anchor="middle"')
    return f'<g class="rise" style="animation-delay:{(position + 1) * 0.1:.2f}s">{title}</g>'


def render_cards(content: Content, assets_path: Path, logos_path: Path) -> None:
    """Reescreve a pasta cards/ de cada tema; um card tirado do JSON desaparece também do disco."""
    for theme, palette in THEMES.items():
        folder = assets_path / theme / "cards"
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob("*.svg"):
            old.unlink()
        repos = content.repos
        more = more_card(repos_block(content))
        if more is not None:
            count = more[0]
            body = more_body(count, len(repos))
            (folder / "more.svg").write_text(svg(WIDTH, HEIGHT, f"{count} more repositories", FONT_CSS + RISE_CSS, body, palette), encoding="utf-8")
        for position, repo in enumerate(repos):
            body = card_body(repo, position, logos_path)
            (folder / f"{repo.id}.svg").write_text(svg(WIDTH, HEIGHT, repo.title, FONT_CSS + RISE_CSS, body, palette), encoding="utf-8")
