# shellcheck shell=bash
# Funções partilhadas pelo pre-commit e pelos seus passos. Carrega-se com `source`; não se executa.

log() {
    echo "[pre-commit] $*"
}

fail() {
    echo "[pre-commit] erro: $1 — commit abortado (OVERRIDE_PRE_COMMIT=1 para ignorar)." >&2
    exit 1
}
