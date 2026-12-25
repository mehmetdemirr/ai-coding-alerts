#!/bin/sh
# ai-coding-alerts installer.
#
#   curl -fsSL https://raw.githubusercontent.com/mehmetdemirr/ai-coding-alerts/main/install.sh | sh
#
# Installs the ai-alerts CLI (preferring pipx, falling back to a private venv)
# and registers hooks for Devin, Claude Code and Codex.

set -eu

REPO_URL="https://github.com/mehmetdemirr/ai-coding-alerts.git"
PIP_PACKAGE="git+${REPO_URL}"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}/ai-coding-alerts"
BIN_DIR="$HOME/.local/bin"

log() {
    printf '%s\n' "$*"
}

fail() {
    printf 'error: %s\n' "$*" >&2
    exit 1
}

need_cmd() {
    command -v "$1" >/dev/null 2>&1
}

find_python() {
    for candidate in python3 python; do
        if need_cmd "$candidate"; then
            version="$("$candidate" -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null || echo 0.0)"
            major="${version%%.*}"
            minor="${version##*.}"
            if [ "$major" -ge 3 ] && [ "$minor" -ge 9 ]; then
                printf '%s' "$candidate"
                return 0
            fi
        fi
    done
    return 1
}

install_with_pipx() {
    log "Installing with pipx..."
    if pipx list 2>/dev/null | grep -q "ai-coding-alerts"; then
        pipx upgrade ai-coding-alerts || pipx install --force "$PIP_PACKAGE"
    else
        pipx install "$PIP_PACKAGE"
    fi
}

install_with_venv() {
    python_cmd="$1"
    log "pipx not found; installing into a private venv at $DATA_HOME"
    mkdir -p "$DATA_HOME" "$BIN_DIR"
    "$python_cmd" -m venv "$DATA_HOME/venv" || fail "could not create venv (python3-venv missing?)"
    "$DATA_HOME/venv/bin/pip" install --quiet --upgrade pip >/dev/null 2>&1 || true
    "$DATA_HOME/venv/bin/pip" install --quiet --upgrade "$PIP_PACKAGE" || fail "pip install failed"
    ln -sf "$DATA_HOME/venv/bin/ai-alerts" "$BIN_DIR/ai-alerts"
    log "Linked $BIN_DIR/ai-alerts"
}

main() {
    log "ai-coding-alerts installer"

    need_cmd git || fail "git is required"

    if ! python_cmd="$(find_python)"; then
        fail "python 3.9+ is required"
    fi

    if need_cmd pipx; then
        install_with_pipx
    else
        install_with_venv "$python_cmd"
    fi

    if ! need_cmd ai-alerts; then
        if [ -x "$BIN_DIR/ai-alerts" ]; then
            case ":$PATH:" in
                *":$BIN_DIR:"*) ;;
                *) log "note: $BIN_DIR is not on PATH; hooks use absolute paths so this is fine, but add it for CLI use" ;;
            esac
            AI_ALERTS="$BIN_DIR/ai-alerts"
        elif need_cmd ai-alerts; then
            AI_ALERTS="ai-alerts"
        else
            fail "ai-alerts binary not found after install"
        fi
    else
        AI_ALERTS="ai-alerts"
    fi

    log "Registering agent hooks..."
    "$AI_ALERTS" install

    cat <<'EOF'

Installation complete.

  ai-alerts test permission    fire a test permission alert
  ai-alerts test complete      fire a test completion alert
  ai-alerts status             show configuration and hook status
  ai-alerts doctor             diagnose platform capabilities
  ai-alerts snooze 15          mute alerts for 15 minutes

Hooks activate in NEW agent sessions. On Codex, approve the hooks once
via the /hooks review flow inside codex.
EOF
}

main "$@"
