"""Testes do cálculo do "+n": repos com commits menos os que já têm card, sem chamar a API."""
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import more_repos  # noqa: E402
from profile_content import load_content  # noqa: E402

TEXT = '{"blocks": [{"type": "repos", "more": {"enabled": true, "count": 5}}]}'


class MoreReposTest(unittest.TestCase):
    def test_shown_repos_only_lists_github_cards(self) -> None:
        shown = more_repos.shown_repos(load_content())
        self.assertEqual(
            shown,
            {
                "carlossoliveira/ebpf-packet-loss-emulator",
                "carlossoliveira/googol",
                "franciscacesar-haupper/projeto-so",
                "franciscacesar-haupper/projetobd",
                "franciscacesar-haupper/projetorc",
                "franciscacesar-haupper/poao_project1",
            },
        )

    def test_contributed_repos_reads_every_page(self) -> None:
        pages: dict[int, list[dict[str, Any]]] = {
            1: [{"repository": {"full_name": "A/x"}}] * more_repos.PER_PAGE,
            2: [{"repository": {"full_name": "B/y"}}],
        }
        original_fetch, original_pause = more_repos.fetch_page, more_repos.PAUSE

        def fake_fetch(login: str, page: int, token: str) -> list[dict[str, Any]]:
            return pages[page]

        more_repos.fetch_page = fake_fetch
        more_repos.PAUSE = 0
        try:
            self.assertEqual(more_repos.contributed_repos("me", "token"), {"a/x", "b/y"})
        finally:
            more_repos.fetch_page, more_repos.PAUSE = original_fetch, original_pause

    def test_write_count_changes_only_the_number(self) -> None:
        original = more_repos.CONTENT_PATH
        with tempfile.TemporaryDirectory() as folder:
            more_repos.CONTENT_PATH = Path(folder) / "content.json"
            more_repos.CONTENT_PATH.write_text(TEXT, encoding="utf-8")
            try:
                self.assertTrue(more_repos.write_count(7))
                self.assertEqual(more_repos.CONTENT_PATH.read_text(encoding="utf-8"), TEXT.replace('"count": 5', '"count": 7'))
                self.assertFalse(more_repos.write_count(7))
            finally:
                more_repos.CONTENT_PATH = original


if __name__ == "__main__":
    unittest.main()
