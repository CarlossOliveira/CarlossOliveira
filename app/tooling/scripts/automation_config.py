"""Único leitor do automation.config.yml (interruptores e parâmetros dos workflows do GitHub).

Uso:
    python3 automation_config.py github <workflow>   linhas `nome=valor` para o $GITHUB_OUTPUT (job `config`)
    python3 automation_config.py get <caminho.pontilhado>   um valor, para os git hooks (true/false ou texto)

Um ficheiro inválido sai com código 1, para o CI falhar em vez de seguir com um palpite.
"""
import json
import sys
from pathlib import Path
from typing import Any

import yaml

CONFIG_PATH = Path(__file__).resolve().parents[3] / "automation.config.yml"

TOGGLE: dict[str, Any] = {"enabled": "boolean"}
JOB: dict[str, Any] = {**TOGGLE, "config": {"timeoutMinutes": "number"}}

# Cada chave listada é obrigatória e qualquer outra é rejeitada. As folhas são "boolean", "number" (positivo) ou "string" (não vazia).
SHAPE: dict[str, Any] = {
    "hooks": {
        "readme": {**TOGGLE, "config": {"script": "string", "triggers": "string", "stage": "string"}},
    },
    "workflows": {
        "graph": {**TOGGLE, "jobs": {"render": JOB, "commit": JOB}},
        "repos": {**TOGGLE, "jobs": {"count": JOB, "commit": JOB}},
        "readme": {**TOGGLE, "jobs": {"check": JOB}},
        "security": {**TOGGLE, "jobs": {"dependencies": JOB}},
    },
}


def check_leaf(value: Any, kind: str, path: str) -> None:
    if kind == "boolean":
        if not isinstance(value, bool):
            raise ValueError(f"{path}: tem de ser true ou false")
    elif kind == "number":
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            raise ValueError(f"{path}: tem de ser um número positivo")
    elif kind == "string":
        if not isinstance(value, str) or not value:
            raise ValueError(f"{path}: tem de ser texto não vazio")
    else:
        raise ValueError(f'{path}: tipo "{kind}" desconhecido no SHAPE')


def check_value(value: Any, shape: Any, path: str) -> None:
    if isinstance(shape, str):
        check_leaf(value, shape, path)
        return
    if not isinstance(value, dict):
        raise ValueError(f"{path}: tem de ser um mapa")
    # Um erro de escrita como "enabeld: false" tem de falhar, em vez de deixar o interruptor real ligado.
    for key in value:
        if key not in shape:
            raise ValueError(f"{path}.{key}: chave desconhecida (conhecidas: {', '.join(shape)})")
    for key in shape:
        if key not in value:
            raise ValueError(f"{path}.{key}: em falta")
        check_value(value[key], shape[key], f"{path}.{key}")


def parse_config(text: str) -> dict[str, Any]:
    config = yaml.safe_load(text)
    check_value(config, SHAPE, "automation.config.yml")
    return config


def github_outputs(config: dict[str, Any], workflow_name: str) -> list[str]:
    workflows = config["workflows"]
    if workflow_name not in workflows:
        raise ValueError(f"{workflow_name}: workflow inexistente no automation.config.yml")
    workflow = workflows[workflow_name]
    jobs: dict[str, bool] = {}
    timeouts: dict[str, float] = {}
    for job_id, job in workflow["jobs"].items():
        jobs[job_id] = job["enabled"]
        timeouts[job_id] = job["config"]["timeoutMinutes"]
    return [
        f"enabled={'true' if workflow['enabled'] else 'false'}",
        f"jobs={json.dumps(jobs, separators=(',', ':'))}",
        f"timeouts={json.dumps(timeouts, separators=(',', ':'))}",
    ]


def get_value(config: dict[str, Any], dotted_path: str) -> str:
    value: Any = config
    for key in dotted_path.split("."):
        if not isinstance(value, dict) or key not in value:
            raise ValueError(f"{dotted_path}: inexistente no automation.config.yml")
        value = value[key]
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (str, int, float)):
        return str(value)
    raise ValueError(f"{dotted_path}: não é um valor simples")


def main(args: list[str]) -> None:
    if len(args) != 2 or args[0] not in ("github", "get"):
        raise ValueError("uso: automation_config.py github <workflow> | get <caminho.pontilhado>")
    config = parse_config(CONFIG_PATH.read_text(encoding="utf-8"))
    if args[0] == "get":
        print(get_value(config, args[1]))
    else:
        print("\n".join(github_outputs(config, args[1])))


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (ValueError, OSError, yaml.YAMLError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
