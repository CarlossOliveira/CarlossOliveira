"""Testes do content.json e da geração do README: validação de entrada e adicionar/tirar cards e skills."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from profile_content import ASSETS_PATH, CONTENT_PATH, LOGOS_PATH, README_PATH, parse_content  # noqa: E402
from render_cards import render_cards  # noqa: E402
from render_readme import render_readme  # noqa: E402
from skills_graph import GRID_COLS, GRID_ROWS, build_graph, cell_owner  # noqa: E402

DATA: dict[str, Any] = json.loads(CONTENT_PATH.read_text(encoding="utf-8"))


def edited() -> dict[str, Any]:
    return copy.deepcopy(DATA)


class ContentValidationTest(unittest.TestCase):
    def test_rejects_non_https_links(self) -> None:
        for url in ("javascript:alert(1)", "http://example.com", "data:text/html,x", "//example.com"):
            data = edited()
            data["repos"][0]["link"] = url
            with self.assertRaises(ValueError):
                parse_content(data)

    def test_rejects_ids_that_escape_the_folder(self) -> None:
        for repo_id in ("../x", "a/b", ".hidden", ""):
            data = edited()
            data["repos"][0]["id"] = repo_id
            with self.assertRaises(ValueError):
                parse_content(data)

    def test_rejects_unknown_logo_and_unknown_key(self) -> None:
        data = edited()
        data["skills"][0]["items"][0]["logo"] = "does-not-exist"
        with self.assertRaises(ValueError):
            parse_content(data)
        data = edited()
        data["repos"][0]["typo"] = True
        with self.assertRaises(ValueError):
            parse_content(data)


class ReadmeTest(unittest.TestCase):
    def test_committed_readme_matches_content(self) -> None:
        content = parse_content(DATA)
        expected = render_readme(content, build_graph(content.clusters), ASSETS_PATH)
        self.assertEqual(README_PATH.read_text(encoding="utf-8"), expected)

    def test_removing_a_repo_drops_its_card(self) -> None:
        data = edited()
        removed = data["repos"].pop()
        content = parse_content(data)
        with tempfile.TemporaryDirectory() as folder:
            render_cards(content, Path(folder), LOGOS_PATH)
            self.assertFalse((Path(folder) / "light/cards" / f"{removed['id']}.svg").exists())
            self.assertTrue((Path(folder) / "dark/cards" / f"{data['repos'][0]['id']}.svg").exists())

    def test_more_card_can_be_switched_off(self) -> None:
        data = edited()
        for block in data["blocks"]:
            if block["type"] == "repos":
                block["more"]["enabled"] = False
        content = parse_content(data)
        with tempfile.TemporaryDirectory() as folder:
            render_cards(content, Path(folder), LOGOS_PATH)
            self.assertFalse((Path(folder) / "light/cards/more.svg").exists())
        self.assertNotIn("cards/more.svg", render_readme(content, build_graph(content.clusters), ASSETS_PATH))

    def test_skill_without_link_keeps_hover_but_not_href(self) -> None:
        data = edited()
        del data["skills"][0]["items"][0]["link"]
        name = data["skills"][0]["items"][0]["name"]
        content = parse_content(data)
        html = render_readme(content, build_graph(content.clusters), ASSETS_PATH)
        self.assertIn(f'<a title="{name}">', html)

    def test_every_skill_node_is_clickable(self) -> None:
        data = edited()
        data["skills"][-1]["items"].append({"name": "Extra", "logo": "c", "link": "https://example.com"})
        graph = build_graph(parse_content(data).clusters)
        owners: set[str] = set()
        for row in range(GRID_ROWS):
            for column in range(GRID_COLS):
                owner = cell_owner(graph, row, column)
                if owner is not None:
                    owners.add(owner.name)
        expected = {node.name for node in graph.nodes}
        self.assertIn("Extra", expected)
        self.assertEqual(owners, expected)


if __name__ == "__main__":
    unittest.main()
