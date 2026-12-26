"""Install and uninstall hooks for Devin, Claude Code and Codex.

All operations are idempotent: existing ai-coding-alerts hooks are removed
before fresh ones are added, other keys in the tool config files are preserved
untouched, and a timestamped backup is written before every modification.
"""

from __future__ import annotations

import contextlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from . import config as cfg

HOOK_MARKERS = ("ai-alerts", "ai-coding-alerts", "ai_coding_alerts")

CLAUDE_NOTIFICATION_MATCHER = (
    "agent_needs_input|elicitation_dialog|elicitation_url_dialog"
    "|quota_auto_resume_stale|quota_auto_resume_disabled"
)
DEVIN_QUESTION_MATCHER = "^ask_user_question$"


def devin_config_path() -> Path:
    return Path.home() / ".config" / "devin" / "config.json"


def claude_config_path() -> Path:
    return Path.home() / ".claude" / "settings.json"


def codex_config_path() -> Path:
    return Path.home() / ".codex" / "hooks.json"


TOOL_SPECS: dict[str, dict[str, Any]] = {
    "devin": {
        "config_path": devin_config_path,
        "events": {"PermissionRequest": None, "PreToolUse": DEVIN_QUESTION_MATCHER, "Stop": None},
        "detect_binaries": ["devin"],
    },
    "claude": {
        "config_path": claude_config_path,
        "events": {
            "PermissionRequest": None,
            "Notification": CLAUDE_NOTIFICATION_MATCHER,
            "Stop": None,
        },
        "detect_binaries": ["claude"],
    },
    "codex": {
        "config_path": codex_config_path,
        "events": {"PermissionRequest": None, "Stop": None},
        "detect_binaries": ["codex"],
    },
}


def alerts_binary_command() -> str:
    """Absolute command prefix used inside hook definitions.

    Resolution order: ai-alerts on PATH, the running console script itself
    (sys.argv[0], reliable for pipx/venv installs), then python -m fallback.
    """
    candidates = []
    found = shutil.which("ai-alerts")
    if found:
        candidates.append(found)
    argv0 = sys.argv[0] if sys.argv and sys.argv[0] else ""
    # Only trust argv0 when it really is the console script — running via
    # `python -m` sets argv0 to a package __main__.py path instead.
    if argv0 and Path(argv0).name.lower().startswith("ai-alerts") and Path(argv0).exists():
        candidates.append(argv0)
    for candidate in candidates:
        try:
            path = str(Path(candidate).resolve())
        except Exception:
            continue
        if Path(path).exists():
            return f'"{path}"' if " " in path else path
    python = sys.executable
    if " " in python:
        python = f'"{python}"'
    return f"{python} -m ai_coding_alerts"


def hook_command(tool: str, event: str) -> str:
    base = alerts_binary_command()
    if sys.platform == "win32":
        return f"{base} hook {tool} {event}"
    nohup = "/usr/bin/nohup" if Path("/usr/bin/nohup").exists() else "nohup"
    return f"{nohup} {base} hook {tool} {event} <&0 >/dev/null 2>&1 &"


def is_our_hook(entry: dict[str, Any]) -> bool:
    for hook in entry.get("hooks") or []:
        command = str((hook or {}).get("command") or "")
        if any(marker in command for marker in HOOK_MARKERS):
            return True
    return False


def make_hook_entry(event: str, tool: str, matcher: str | None) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "hooks": [
            {
                "type": "command",
                "command": hook_command(tool, event),
                "timeout": 5,
            }
        ]
    }
    if matcher:
        entry["matcher"] = matcher
    return entry


def load_json_file(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def backup_file(path: Path) -> Path | None:
    if not path.exists():
        return None
    backup_dir = cfg.data_dir() / "backups" / time.strftime("%Y%m%d-%H%M%S")
    backup_dir.mkdir(parents=True, exist_ok=True)
    target = backup_dir / path.name
    shutil.copy2(path, target)
    return target


def write_json_file(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def tool_installed(tool: str) -> bool:
    spec = TOOL_SPECS[tool]
    if spec["config_path"]().exists():
        return True
    return any(shutil.which(binary) for binary in spec["detect_binaries"])


def install_tool_hooks(tool: str) -> dict[str, Any]:
    spec = TOOL_SPECS[tool]
    path = spec["config_path"]()
    data = load_json_file(path)
    hooks = data.get("hooks")
    if not isinstance(hooks, dict):
        hooks = {}

    removed = 0
    added = 0
    for event, matcher in spec["events"].items():
        entries = hooks.get(event)
        if not isinstance(entries, list):
            entries = []
        kept = []
        for entry in entries:
            if isinstance(entry, dict) and is_our_hook(entry):
                removed += 1
            else:
                kept.append(entry)
        kept.append(make_hook_entry(event, tool, matcher))
        added += 1
        hooks[event] = kept

    data["hooks"] = hooks
    backup = backup_file(path)
    write_json_file(path, data)
    return {
        "tool": tool,
        "config": str(path),
        "removed": removed,
        "added": added,
        "backup": str(backup) if backup else "",
    }


def uninstall_tool_hooks(tool: str) -> dict[str, Any]:
    spec = TOOL_SPECS[tool]
    path = spec["config_path"]()
    data = load_json_file(path)
    hooks = data.get("hooks")
    removed = 0
    if isinstance(hooks, dict):
        for event in list(hooks.keys()):
            entries = hooks.get(event)
            if not isinstance(entries, list):
                continue
            kept = []
            for entry in entries:
                if isinstance(entry, dict) and is_our_hook(entry):
                    removed += 1
                else:
                    kept.append(entry)
            if kept:
                hooks[event] = kept
            else:
                del hooks[event]
        if not hooks:
            data.pop("hooks", None)
        else:
            data["hooks"] = hooks
    backup = backup_file(path)
    if path.exists() or data:
        write_json_file(path, data)
    return {"tool": tool, "config": str(path), "removed": removed, "backup": str(backup) if backup else ""}


def hooks_status(tool: str) -> dict[str, Any]:
    spec = TOOL_SPECS[tool]
    path = spec["config_path"]()
    data = load_json_file(path)
    hooks = data.get("hooks")
    installed_events = []
    if isinstance(hooks, dict):
        for event, entries in hooks.items():
            if isinstance(entries, list) and any(isinstance(e, dict) and is_our_hook(e) for e in entries):
                installed_events.append(event)
    return {
        "tool": tool,
        "config_exists": path.exists(),
        "events": sorted(installed_events),
        "installed": bool(installed_events),
    }


def compile_macos_popup() -> dict[str, Any]:
    """Compile the native Swift popup helper on macOS. Best-effort."""
    if sys.platform != "darwin":
        return {"compiled": False, "reason": "not-macos"}
    swiftc = shutil.which("swiftc")
    if not swiftc:
        return {"compiled": False, "reason": "swiftc-missing"}
    source = Path(__file__).resolve().parent / "assets" / "popup.swift"
    if not source.exists():
        return {"compiled": False, "reason": "source-missing"}
    target = cfg.popup_binary_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        result = subprocess.run(
            [swiftc, "-O", str(source), "-o", str(target)],
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )
    except Exception as exc:
        return {"compiled": False, "reason": f"error:{exc.__class__.__name__}"}
    if result.returncode != 0 or not target.exists():
        return {"compiled": False, "reason": "compile-failed", "stderr": result.stderr[-300:]}
    with contextlib.suppress(OSError):
        target.chmod(0o700)
    return {"compiled": True, "path": str(target)}


def install(tools: list[str] | None = None) -> list[dict[str, Any]]:
    cfg.ensure_config_exists()
    cfg.lockdown_permissions()
    results = []
    selected = tools or [tool for tool in TOOL_SPECS if tool_installed(tool)]
    if not selected:
        selected = list(TOOL_SPECS)
    for tool in selected:
        results.append(install_tool_hooks(tool))
    popup_result = compile_macos_popup()
    results.append({"tool": "popup", **popup_result})
    return results


def uninstall(tools: list[str] | None = None) -> list[dict[str, Any]]:
    selected = tools or list(TOOL_SPECS)
    return [uninstall_tool_hooks(tool) for tool in selected]
