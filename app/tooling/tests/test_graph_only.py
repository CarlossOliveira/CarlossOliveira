"""Testes do graph_only.py com um SVG sintético no formato isométrico da github-profile-3d-contrib."""
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from graph_only import DAY_STEP_Y, SIDE_SCALE, SVG_NS, convert, read_cubes  # noqa: E402

WEEKS = 3
STYLE = "".join(f".cont-{face}-{level} {{ fill: #{level}{level}{level}; }}" for face in ("top", "left", "right") for level in range(5))


def cube(week: int, day: int, level: int, height: float) -> str:
    """Põe o cubo onde a ferramenta o poria: x anda com (semana - dia), a base com (semana + dia)."""
    x = 20 * (week - day)
    base = 10 + week + day
    y = base * DAY_STEP_Y - SIDE_SCALE * height
    return f'<g transform="translate({x} {y:.3f})"><rect class="cont-top-{level}"/><rect height="{height}"/></g>'


def tool_svg() -> tuple[str, set[tuple[int, int, int, float]]]:
    cells: set[tuple[int, int, int, float]] = set()
    parts: list[str] = []
    for week in range(WEEKS):
        for day in range(7):
            level = (week + day) % 5
            height = 3.0 + week + day
            cells.add((week, day, level, height))
            parts.append(cube(week, day, level, height))
    return f'<svg xmlns="{SVG_NS}"><style>{STYLE}</style><g>{"".join(parts)}</g></svg>', cells


class GraphOnlyTest(unittest.TestCase):
    def test_reads_back_every_cube(self) -> None:
        text, cells = tool_svg()
        groups = [child for child in ET.fromstring(text) if child.tag.endswith("g")]
        self.assertEqual(set(read_cubes(groups[0])), cells)

    def test_convert_keeps_only_the_bars(self) -> None:
        text, cells = tool_svg()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "graph.svg"
            path.write_text(text, encoding="utf-8")
            convert(path)
            output = path.read_text(encoding="utf-8")
        root = ET.fromstring(output)
        self.assertEqual(root.get("role"), "img")
        self.assertEqual(output.count('class="wk"'), WEEKS)
        self.assertEqual(output.count("<rect "), len(cells))
        self.assertIn("stroke: #444", output)
        self.assertIn("prefers-reduced-motion", output)

    def test_rejects_a_file_without_cubes(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "empty.svg"
            path.write_text(f'<svg xmlns="{SVG_NS}"><style></style><g></g></svg>', encoding="utf-8")
            with self.assertRaises(ValueError):
                convert(path)


if __name__ == "__main__":
    unittest.main()
