"""Atualiza o `count` do card "+n" do content.json: repos públicos com commits do utilizador, menos os que já têm card.

Uso: GITHUB_TOKEN=... python3 more_repos.py <login>
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from typing import Any

from profile_content import CONTENT_PATH, Content, load_content

API = "https://api.github.com/search/commits"
PER_PAGE = 100
PAUSE = 2.0  # segundos entre páginas; sem pausa o GitHub aplica o limite secundário (403)
MAX_PAGES = 10  # ponytail: a pesquisa só devolve 1000 commits; repos só com commits mais antigos podem faltar
LOGIN = re.compile(r"^[A-Za-z0-9-]+$")
GITHUB_REPO = re.compile(r"^https://github\.com/([^/]+/[^/]+?)/?$")
COUNT = re.compile(r'("more"\s*:\s*\{[^}]*?"count"\s*:\s*)\d+')


def shown_repos(content: Content) -> set[str]:
    """Nomes `dono/repo` dos cards cujo link aponta para o GitHub."""
    names: set[str] = set()
    for repo in content.repos:
        match = GITHUB_REPO.match(repo.link)
        if match:
            names.add(match.group(1).lower())
    return names


def fetch_page(login: str, page: int, token: str) -> list[dict[str, Any]]:
    query = urllib.parse.urlencode({"q": f"author:{login} is:public", "per_page": PER_PAGE, "page": page})
    request = urllib.request.Request(
        f"{API}?{query}",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "profile-more-repos",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)["items"]


def contributed_repos(login: str, token: str) -> set[str]:
    names: set[str] = set()
    for page in range(1, MAX_PAGES + 1):
        if page > 1:
            time.sleep(PAUSE)
        items = fetch_page(login, page, token)
        for item in items:
            names.add(item["repository"]["full_name"].lower())
        if len(items) < PER_PAGE:
            break
    return names


def write_count(count: int) -> bool:
    """Troca só o número no texto, para não reformatar o content.json. Devolve False se nada mudou."""
    text = CONTENT_PATH.read_text(encoding="utf-8")
    updated, found = COUNT.subn(rf"\g<1>{count}", text)
    if found != 1:
        raise ValueError("content.json: não encontrei o bloco repos.more.count")
    if updated == text:
        return False
    CONTENT_PATH.write_text(updated, encoding="utf-8")
    return True


def main(args: list[str]) -> None:
    if len(args) != 1 or not LOGIN.match(args[0]):
        raise ValueError("uso: more_repos.py <login>")
    token = os.environ.get("GITHUB_TOKEN", "")
    if not token:
        raise ValueError("falta o GITHUB_TOKEN")
    count = len(contributed_repos(args[0], token) - shown_repos(load_content()))
    changed = write_count(count)
    print(f"count={count} changed={'true' if changed else 'false'}")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (ValueError, OSError, KeyError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
