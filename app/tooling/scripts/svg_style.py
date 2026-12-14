"""Cores dos temas claro e escuro e o invólucro comum dos SVG do perfil, no estilo do site pessoal."""
from xml.sax.saxutils import escape

LIGHT: dict[str, str] = {"ink": "#000000", "muted": "#474747", "faint": "#cccccc"}
DARK: dict[str, str] = {"ink": "#ffffff", "muted": "#b8b8b8", "faint": "#333333"}
THEMES: dict[str, dict[str, str]] = {"light": LIGHT, "dark": DARK}
# Escala única de tamanhos; os SVG feitos à mão usam os mesmos valores.
SIZE_HEADING = 44
SIZE_TITLE = 22
SIZE_TEXT = 18
SIZE_SMALL = 14  # botões, etiquetas e títulos de grupo
FONT_CSS = ".s{font-family:'Satoshi-Variable','Satoshi',ui-sans-serif,system-ui,-apple-system,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif}"
RISE_CSS = (
    ".rise{opacity:0;animation:rise .9s cubic-bezier(.2,.7,.2,1) forwards}"
    "@keyframes rise{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:translateY(0)}}"
    "@media (prefers-reduced-motion:reduce){.rise{animation:none;opacity:1}}"
)


def text(x: float, y: float, size: float, fill: str, content: str, weight: int = 400, extra: str = "") -> str:
    attributes = f" {extra}" if extra else ""
    return f'<text class="s" x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="var(--{fill})"{attributes}>{escape(content)}</text>'


def svg(width: int, height: int, label: str, css: str, body: str, palette: dict[str, str]) -> str:
    """Fecha um corpo com `var(--cor)` num SVG completo, já com as cores do tema."""
    for key, value in palette.items():
        body = body.replace(f"var(--{key})", value)
    return (
        f'<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" fill="none" xmlns="http://www.w3.org/2000/svg" '
        f'role="img" aria-label="{escape(label, {chr(34): "&quot;"})}"><style>{css}</style>{body}</svg>'
    )
