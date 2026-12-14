"""Impõe a ordem das camadas em app/tooling/scripts: cada módulo só importa módulos de camadas abaixo da sua."""
import ast
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"

# De baixo para cima. Um módulo novo tem de entrar aqui, senão o teste falha.
LAYERS: list[list[str]] = [
    ["automation_config", "graph_only", "svg_style"],
    ["profile_content"],
    ["skills_graph", "more_repos"],
    ["render_cards", "render_readme", "render_skills"],
    ["render_profile"],
]


def layer_of() -> dict[str, int]:
    levels: dict[str, int] = {}
    for level, modules in enumerate(LAYERS):
        for module in modules:
            levels[module] = level
    return levels


def local_imports(path: Path, known: set[str]) -> set[str]:
    imported: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imported.add(node.module.split(".")[0])
    return imported & known


class LayersTest(unittest.TestCase):
    def test_every_script_is_declared(self) -> None:
        modules = {path.stem for path in SCRIPTS.glob("*.py")}
        self.assertEqual(modules, set(layer_of()))

    def test_imports_only_point_down(self) -> None:
        levels = layer_of()
        for path in sorted(SCRIPTS.glob("*.py")):
            for imported in local_imports(path, set(levels)):
                self.assertLess(levels[imported], levels[path.stem], f"{path.stem} importa {imported}")


if __name__ == "__main__":
    unittest.main()
