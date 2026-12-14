#!/usr/bin/env bash
# Passo do pre-commit: regenera o README.md e os cards e adiciona-os ao commit, só se o commit mexer nas fontes (triggers).
# Corre a partir da raiz do repo (o .githooks/pre-commit faz o cd).
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/../lib/log.sh"

SCRIPT="$(python3 app/tooling/scripts/automation_config.py get hooks.readme.config.script)"
TRIGGERS="$(python3 app/tooling/scripts/automation_config.py get hooks.readme.config.triggers)"
STAGE="$(python3 app/tooling/scripts/automation_config.py get hooks.readme.config.stage)"

# Listas de caminhos separadas por espaços, por isso sem aspas.
# shellcheck disable=SC2086
if [ -z "$(git diff --cached --name-only -- $TRIGGERS)" ]; then
    log "readme: nenhuma fonte alterada — a saltar"
    exit 0
fi

log "a regenerar o README"
python3 "$SCRIPT" || fail "a geração do README falhou"
# STAGE tem vários caminhos separados por espaços, por isso fica sem aspas.
# shellcheck disable=SC2086
git add -- $STAGE
