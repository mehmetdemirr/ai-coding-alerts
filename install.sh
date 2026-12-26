#!/bin/sh
# ai-coding-alerts installer.
#
#   curl -fsSL https://raw.githubusercontent.com/mehmetdemirr/ai-coding-alerts/main/install.sh | sh
#
# Installs the ai-alerts CLI (preferring pipx, falling back to a private venv)
# and registers hooks for Devin, Claude Code and Codex. By default it installs
# the newest stable release tag; set AI_ALERTS_REF=main for the bleeding edge.

set -eu

REPO_URL="https://github.com/mehmetdemirr/ai-coding-alerts.git"
PIP_PACKAGE=""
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
            if [ "$major" -gt 3 ] || { [ "$major" -eq 3 ] && [ "$minor" -ge 10 ]; }; then
                printf '%s' "$candidate"
                return 0
            fi
        fi
    done
    return 1
}

latest_release_tag() {
    python_cmd="$1"
    git ls-remote --tags "$REPO_URL" 2>/dev/null | "$python_cmd" -c '
import re
import sys

versions = []
for line in sys.stdin:
    parts = line.strip().split()
    if len(parts) != 2:
        continue
    match = re.fullmatch(r"refs/tags/v(\d+)\.(\d+)\.(\d+)(?:\^\{\})?", parts[1])
    if match:
        versions.append(tuple(int(part) for part in match.groups()))
if versions:
    version = max(versions)
    print("v%d.%d.%d" % version)
'
}

resolve_ref() {
    if [ -n "${AI_ALERTS_REF:-}" ]; then
        printf '%s' "$AI_ALERTS_REF"
        return
    fi
    tag="$(latest_release_tag "$1" 2>/dev/null || true)"
    if [ -n "$tag" ]; then
        printf '%s' "$tag"
    else
        printf '%s' "main"
    fi
}

install_with_pipx() {
    log "Installing with pipx..."
    pipx install --force "$PIP_PACKAGE"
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
        fail "python 3.10+ is required"
    fi

    ref="$(resolve_ref "$python_cmd")"
    PIP_PACKAGE="git+${REPO_URL}@${ref}"
    log "Installing ref: $ref"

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
