"""Configuration loading, saving and data-directory resolution."""

from __future__ import annotations

import contextlib
import copy
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

APP_NAME = "ai-coding-alerts"


def data_dir() -> Path:
    """Per-user data directory for config, logs, state and compiled helpers."""
    override = os.environ.get("AI_ALERTS_HOME")
    if override:
        return Path(override).expanduser()
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        return Path(base) / APP_NAME
    if sys.platform == "darwin":
        return Path.home() / ".config" / APP_NAME
    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg).expanduser() if xdg else Path.home() / ".config"
    return base / APP_NAME


def config_path() -> Path:
    return data_dir() / "config.json"


def log_path() -> Path:
    return data_dir() / "alerts.log"


def state_path() -> Path:
    return data_dir() / "state.json"


def snooze_path() -> Path:
    return data_dir() / "snooze_until"


def popup_pid_path() -> Path:
    return data_dir() / "popup.pid"


def popup_binary_path() -> Path:
    name = "popup.exe" if sys.platform == "win32" else "popup"
    return data_dir() / name


def atomic_write_text(path: Path, content: str) -> None:
    """Write text atomically, preserving the existing file mode when present."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_name = ""
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=path.parent, prefix=f".{path.name}.", delete=False
        ) as handle:
            temp_name = handle.name
            handle.write(content)
        temp_path = Path(temp_name)
        try:
            mode = path.stat().st_mode & 0o777
        except OSError:
            mode = None
        if mode is not None:
            with contextlib.suppress(OSError):
                temp_path.chmod(mode)
        os.replace(temp_path, path)
    finally:
        if temp_name:
            with contextlib.suppress(FileNotFoundError):
                os.unlink(temp_name)


DEFAULT_CONFIG: dict[str, Any] = {
    "enabled": True,
    "sound": True,
    "notifications": True,
    "log": True,
    "include_details": False,
    "suppress_when_frontmost": False,
    "focus_attention": True,
    "focus_complete": False,
    "popup": True,
    "popup_all_screens": False,
    "popup_replaces_notification": False,
    "popup_durations": {
        "attention": 0,
        "complete": 6,
        "info": 8,
    },
    "popup_colors": {
        "attention": "",
        "complete": "",
        "info": "",
    },
    "popup_size": {
        "width": 640,
        "height": 230,
    },
    "popup_button": "",
    "popup_hint": "",
    "popup_position": "center",
    "sound_volume": 1.0,
    "dedupe_seconds": 2,
    "ui_language": "auto",
    "target_apps": {
        "devin": "Devin",
        "claude": "",
        "codex": "",
    },
    "sounds": {
        "attention": "Ping",
        "complete": "Glass",
        "info": "Pop",
    },
    "messages": {},
}

DEFAULT_MESSAGES: dict[str, str] = {
    "attention_permission_title": "{label} needs permission",
    "attention_permission_message": "Approval required for {tool_name}",
    "attention_input_title": "{label} is waiting for input",
    "attention_input_message": "The agent is waiting for your answer",
    "attention_elicitation_title": "{label} is waiting for input",
    "attention_elicitation_message": "A question dialog is waiting for an answer",
    "attention_quota_title": "{label} needs attention",
    "attention_quota_message": "Action required after quota wait",
    "complete_title": "{label} finished",
    "complete_message": "Response is ready",
    "info_title": "{label} notification",
}


def deep_merge(default: Any, override: Any) -> Any:
    if isinstance(default, dict) and isinstance(override, dict):
        merged = copy.deepcopy(default)
        for key, value in override.items():
            merged[key] = deep_merge(default.get(key), value)
        return merged
    return override if override is not None else default


def load_config() -> dict[str, Any]:
    path = config_path()
    if not path.exists():
        return copy.deepcopy(DEFAULT_CONFIG)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return copy.deepcopy(DEFAULT_CONFIG)
    if not isinstance(data, dict):
        return copy.deepcopy(DEFAULT_CONFIG)
    return deep_merge(DEFAULT_CONFIG, data)


def load_raw_config() -> dict[str, Any]:
    path = config_path()
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_config(data: dict[str, Any]) -> None:
    path = config_path()
    atomic_write_text(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    with contextlib.suppress(OSError):
        path.chmod(0o600)


def ensure_config_exists() -> None:
    if not config_path().exists():
        save_config(load_config())


def set_config_value(dotted_key: str, raw_value: str) -> None:
    """Set a config key using dotted notation, parsing the value as JSON when possible."""
    try:
        value = json.loads(raw_value)
    except Exception:
        value = raw_value
    data = load_raw_config() or load_config()
    keys = dotted_key.split(".")
    node = data
    for key in keys[:-1]:
        child = node.get(key)
        if not isinstance(child, dict):
            child = {}
            node[key] = child
        node = child
    node[keys[-1]] = value
    save_config(data)


def lockdown_permissions() -> None:
    """Best-effort tightening of data-dir permissions on POSIX systems."""
    if sys.platform == "win32":
        return
    with contextlib.suppress(OSError):
        data_dir().chmod(0o700)
    for path in (config_path(), log_path(), state_path(), snooze_path()):
        try:
            if path.exists():
                path.chmod(0o600)
        except OSError:
            pass
