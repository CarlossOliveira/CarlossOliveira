"""Lê e valida o content.json, a fonte de verdade dos textos, links, cards e skills do perfil."""
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[3]
RESOURCES = ROOT / "app/services/profile/resources"
CONTENT_PATH = RESOURCES / "content.json"
ASSETS_PATH = RESOURCES / "assets"
LOGOS_PATH = RESOURCES / "logos"
README_PATH = ROOT / "README.md"

# SECURITY: ids e logos viram nomes de ficheiro; só letras, dígitos e hífen, sem `..` nem `/`.
SAFE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]*$")
BLOCK_TYPES = ("banner", "buttons", "skills", "repos", "gallery")


@dataclass(frozen=True)
class Skill:
    name: str
    logo: str
    link: str | None


@dataclass(frozen=True)
class Cluster:
    title: str
    centre: tuple[float, float]
    items: list[Skill]


@dataclass(frozen=True)
class Repo:
    id: str
    title: str
    description: list[str]
    stack: list[str]
    link: str


@dataclass(frozen=True)
class Content:
    links: dict[str, str]
    clusters: list[Cluster]
    repos: list[Repo]
    blocks: list[dict[str, Any]]


def check_url(where: str, url: Any) -> str:
    # SECURITY: o README só aponta para https, nunca para javascript:, data: ou http.
    if not isinstance(url, str):
        raise ValueError(f"{where}: o URL tem de ser texto")
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError(f"{where}: o URL tem de ser https absoluto ({url})")
    return url


def check_text(where: str, value: Any) -> str:
    if not isinstance(value, str) or value.strip() == "":
        raise ValueError(f"{where}: tem de ser um texto não vazio")
    return value


def check_logo(where: str, logo: Any, logos_path: Path) -> str:
    if not isinstance(logo, str) or not SAFE_NAME.match(logo):
        raise ValueError(f"{where}: nome de logótipo inválido ({logo})")
    if not (logos_path / f"{logo}.svg").is_file():
        raise ValueError(f"{where}: falta o ficheiro logos/{logo}.svg")
    return logo


def check_keys(where: str, value: Any, keys: set[str]) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{where}: tem de ser um objeto")
    if set(value) != keys:
        raise ValueError(f"{where}: as chaves têm de ser {sorted(keys)}, encontrei {sorted(value)}")
    return value


def parse_clusters(raw: Any, logos_path: Path) -> list[Cluster]:
    if not isinstance(raw, list) or not raw:
        raise ValueError("skills: tem de ser uma lista de grupos")
    clusters: list[Cluster] = []
    seen: set[str] = set()
    for index, group in enumerate(raw):
        where = f"skills[{index}]"
        check_keys(where, group, {"title", "centre", "items"})
        centre = group["centre"]
        if not isinstance(centre, list) or len(centre) != 2 or not all(isinstance(value, (int, float)) for value in centre):
            raise ValueError(f"{where}.centre: tem de ser [x, y]")
        items: list[Skill] = []
        for position, item in enumerate(group["items"]):
            item_where = f"{where}.items[{position}]"
            check_keys(item_where, {key: value for key, value in item.items() if key != "link"}, {"name", "logo"})
            name = check_text(f"{item_where}.name", item["name"])
            if name in seen:
                raise ValueError(f"{item_where}: skill repetida ({name})")
            seen.add(name)
            items.append(Skill(name, check_logo(item_where, item["logo"], logos_path), check_url(item_where, item["link"]) if "link" in item else None))
        if not items:
            raise ValueError(f"{where}.items: o grupo não tem skills")
        clusters.append(Cluster(check_text(f"{where}.title", group["title"]), (float(centre[0]), float(centre[1])), items))
    return clusters


def parse_repos(raw: Any, logos_path: Path) -> list[Repo]:
    if not isinstance(raw, list):
        raise ValueError("repos: tem de ser uma lista")
    repos: list[Repo] = []
    seen: set[str] = set()
    for index, item in enumerate(raw):
        where = f"repos[{index}]"
        check_keys(where, item, {"id", "title", "description", "stack", "link"})
        repo_id = item["id"]
        if not isinstance(repo_id, str) or not SAFE_NAME.match(repo_id) or repo_id in seen:
            raise ValueError(f"{where}.id: tem de ser único, só com letras, dígitos e hífen ({repo_id})")
        seen.add(repo_id)
        description = [check_text(f"{where}.description", line) for line in item["description"]]
        stack = [check_logo(f"{where}.stack", logo, logos_path) for logo in item["stack"]]
        repos.append(Repo(repo_id, check_text(f"{where}.title", item["title"]), description, stack, check_url(where, item["link"])))
    return repos


def parse_content(data: Any, logos_path: Path = LOGOS_PATH) -> Content:
    check_keys("content.json", data, {"links", "skills", "repos", "blocks"})
    links: dict[str, str] = {}
    for key, url in data["links"].items():
        if isinstance(url, str) and url.startswith("mailto:") and "@" in url[7:] and not any(c in url for c in " <>\"'?&"):
            links[key] = url
        else:
            links[key] = check_url(f"links.{key}", url)
    blocks = data["blocks"]
    for index, block in enumerate(blocks):
        if not isinstance(block, dict) or block.get("type") not in BLOCK_TYPES:
            raise ValueError(f"blocks[{index}]: o tipo tem de ser um de {', '.join(BLOCK_TYPES)}")
    return Content(links, parse_clusters(data["skills"], logos_path), parse_repos(data["repos"], logos_path), blocks)


def more_card(repos_block: dict[str, Any]) -> tuple[int, str | None] | None:
    """Devolve (n, URL) do card "+n" dos repos, ou None se estiver desligado ou n for 0. O URL é opcional."""
    more = repos_block.get("more")
    required = {key: value for key, value in more.items() if key != "link"} if isinstance(more, dict) else more
    check_keys("blocks[repos].more", required, {"enabled", "count"})
    count = required["count"]
    if not isinstance(required["enabled"], bool) or not isinstance(count, int) or isinstance(count, bool) or count < 0:
        raise ValueError("blocks[repos].more: enabled tem de ser booleano e count um inteiro >= 0")
    link = check_url("blocks[repos].more.link", more["link"]) if "link" in more else None
    if not required["enabled"] or count == 0:
        return None
    return count, link


def repos_block(content: Content) -> dict[str, Any]:
    for block in content.blocks:
        if block["type"] == "repos":
            return block
    raise ValueError("blocks: falta o bloco repos")


def load_content() -> Content:
    return parse_content(json.loads(CONTENT_PATH.read_text(encoding="utf-8")))
