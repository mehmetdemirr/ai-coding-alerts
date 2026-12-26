"""Core alert engine: payload normalization, dedupe, snooze, dispatch, logging."""

from __future__ import annotations

import json
import os
import re
import time
from datetime import datetime, timezone
from typing import Any

from . import config as cfg
from .platforms import get_platform

TOOLS = {"devin", "claude", "codex"}
TOOL_LABELS = {
    "devin": "Devin",
    "claude": "Claude",
    "codex": "Codex",
    "test": "AI Coding Alerts",
}

ATTENTION_NOTIFICATION_TYPES = {
    "permission_prompt",
    "agent_needs_input",
    "elicitation_dialog",
    "elicitation_url_dialog",
    "quota_auto_resume_stale",
    "quota_auto_resume_disabled",
}

COMPLETE_NOTIFICATION_TYPES = {
    "agent_completed",
    "auth_success",
    "elicitation_complete",
    "quota_auto_resume_fired",
}

TERM_PROGRAM_APPS = {
    "apple_terminal": "Terminal",
    "iterm.app": "iTerm",
    "iterm2": "iTerm",
    "vscode": "Visual Studio Code",
    "cursor": "Cursor",
    "windsurf": "Windsurf",
    "wezterm": "WezTerm",
    "ghostty": "Ghostty",
    "kitty": "kitty",
    "alacritty": "Alacritty",
    "hyper": "Hyper",
    "tabby": "Tabby",
    "warp": "Warp",
}

SECRET_PATTERNS = [
    (re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._~+/=-]+"), r"\1<redacted>"),
    (re.compile(r"(?i)(authorization\s*[:=]\s*)\S+"), r"\1<redacted>"),
    (re.compile(r"(?i)(api[_-]?key\s*[:=]\s*)\S+"), r"\1<redacted>"),
    (re.compile(r"(?i)(token\s*[:=]\s*)\S+"), r"\1<redacted>"),
    (re.compile(r"(?i)(password\s*[:=]\s*)\S+"), r"\1<redacted>"),
    (re.compile(r"sk-[A-Za-z0-9_-]{12,}"), "<redacted>"),
    (re.compile(r"ghp_[A-Za-z0-9_]{12,}"), "<redacted>"),
    (re.compile(r"github_pat_[A-Za-z0-9_]{12,}"), "<redacted>"),
]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def truncate(text: str, limit: int = 180) -> str:
    text = " ".join(str(text).split())
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


def redact_sensitive(text: str) -> str:
    redacted = str(text)
    for pattern, replacement in SECRET_PATTERNS:
        redacted = pattern.sub(replacement, redacted)
    return redacted


def clean_text(text: str, limit: int = 180) -> str:
    return truncate(redact_sensitive(text), limit)


def project_name(cwd: str) -> str:
    cleaned = str(cwd).rstrip("/\\")
    if not cleaned:
        return ""
    return os.path.basename(cleaned) or cleaned


def compact_tool_input(tool_input: Any) -> str:
    if isinstance(tool_input, dict):
        for key in ("command", "description", "file_path", "path", "prompt"):
            value = tool_input.get(key)
            if value:
                return str(value)
        try:
            return json.dumps(tool_input, ensure_ascii=False, separators=(",", ":"))
        except Exception:
            return str(tool_input)
    return "" if tool_input is None else str(tool_input)


def is_foreign_devin_hook(tool: str, payload: dict[str, Any]) -> bool:
    """Devin imports Claude Code hooks; skip those to avoid duplicate alerts."""
    if tool not in {"claude", "codex"}:
        return False
    if os.environ.get("DEVIN_PROJECT_DIR"):
        return True
    return "cwd" not in payload and "transcript_path" not in payload


def message_text(config: dict[str, Any], key: str, **fmt: str) -> str:
    custom = config.get("messages") or {}
    template = str(custom.get(key) or cfg.DEFAULT_MESSAGES.get(key) or key)
    try:
        return template.format(**fmt)
    except Exception:
        return template


def normalize_event(tool: str, hint: str, payload: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    event = str(payload.get("hook_event_name") or hint or "unknown")
    notification_type = str(payload.get("notification_type") or "")
    tool_name = str(payload.get("tool_name") or "")
    cwd = str(payload.get("cwd") or "")
    project = project_name(cwd)
    label = TOOL_LABELS.get(tool, tool or "AI Coding Alerts")
    fmt = {"label": label, "tool_name": tool_name or "a tool", "project": project}

    question_tool = event == "PreToolUse" and tool_name == "ask_user_question"
    if event == "PermissionRequest" or question_tool or notification_type in ATTENTION_NOTIFICATION_TYPES:
        category = "attention"
        if question_tool:
            title = message_text(config, "attention_input_title", **fmt)
            message = message_text(config, "attention_input_message", **fmt)
        elif event == "PermissionRequest":
            title = message_text(config, "attention_permission_title", **fmt)
            message = message_text(config, "attention_permission_message", **fmt)
        elif notification_type == "permission_prompt":
            title = message_text(config, "attention_permission_title", **fmt)
            message = message_text(config, "attention_input_message", **fmt)
        elif notification_type in {"elicitation_dialog", "elicitation_url_dialog"}:
            title = message_text(config, "attention_elicitation_title", **fmt)
            message = message_text(config, "attention_elicitation_message", **fmt)
        elif notification_type.startswith("quota_auto_resume"):
            title = message_text(config, "attention_quota_title", **fmt)
            message = message_text(config, "attention_quota_message", **fmt)
        else:
            title = message_text(config, "attention_input_title", **fmt)
            message = message_text(config, "attention_input_message", **fmt)
    elif event == "Stop" or notification_type in COMPLETE_NOTIFICATION_TYPES:
        category = "complete"
        title = message_text(config, "complete_title", **fmt)
        message = message_text(config, "complete_message", **fmt)
    else:
        category = "info"
        title = message_text(config, "info_title", **fmt)
        message = str(payload.get("message") or event or "Notification")

    detail = ""
    if config.get("include_details"):
        if event == "PermissionRequest":
            detail = compact_tool_input(payload.get("tool_input"))
        elif event == "Stop":
            detail = str(payload.get("last_assistant_message") or "")
        else:
            detail = str(payload.get("message") or "")
        detail = clean_text(detail)
        if detail:
            message = f"{message}: {detail}"

    return {
        "event": event,
        "notification_type": notification_type,
        "category": category,
        "title": title,
        "message": clean_text(message),
        "subtitle": project,
        "project": project,
        "tool_name": tool_name,
        "session_id": str(payload.get("session_id") or ""),
        "cwd": cwd,
    }


def snooze_remaining() -> float:
    try:
        until = float(cfg.snooze_path().read_text().strip())
    except Exception:
        return 0.0
    return max(0.0, until - time.time())


def read_state() -> dict[str, Any]:
    try:
        data = json.loads(cfg.state_path().read_text())
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def write_state(state: dict[str, Any]) -> None:
    try:
        cfg.data_dir().mkdir(parents=True, exist_ok=True)
        cfg.state_path().write_text(json.dumps(state, ensure_ascii=False, indent=2))
    except Exception:
        pass


def recently_alerted(alert: dict[str, Any], dedupe_seconds: int) -> bool:
    if dedupe_seconds <= 0:
        return False
    state = read_state()
    key = "|".join(
        [
            alert.get("session_id") or "-",
            alert.get("event") or "-",
            alert.get("notification_type") or "-",
            alert.get("category") or "-",
            alert.get("tool_name") or "-",
        ]
    )
    now = time.time()
    last = float(state.get(key) or 0)
    state[key] = now
    cutoff = now - 3600
    for old_key, timestamp in list(state.items()):
        try:
            if float(timestamp) < cutoff:
                del state[old_key]
        except Exception:
            del state[old_key]
    write_state(state)
    return now - last < dedupe_seconds


def append_log(entry: dict[str, Any]) -> None:
    try:
        cfg.data_dir().mkdir(parents=True, exist_ok=True)
        with cfg.log_path().open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False, separators=(",", ":")) + "\n")
    except Exception:
        pass


def should_focus(category: str, config: dict[str, Any]) -> bool:
    if category == "attention":
        return bool(config.get("focus_attention"))
    if category == "complete":
        return bool(config.get("focus_complete"))
    return False


def canonical_app(name: str) -> str:
    value = str(name).strip().lower().replace(".app", "")
    value = " ".join(value.split())
    aliases = {
        "iterm2": "iterm",
        "apple terminal": "terminal",
        "code": "visual studio code",
    }
    return aliases.get(value, value)


def resolve_target_app(tool: str, config: dict[str, Any]) -> str:
    configured = str(config.get("target_apps", {}).get(tool, "") or "").strip()
    if configured:
        return configured
    if tool == "devin":
        return "Devin"

    term_program = os.environ.get("TERM_PROGRAM", "").strip().lower()
    if term_program in TERM_PROGRAM_APPS:
        return TERM_PROGRAM_APPS[term_program]

    if tool == "claude" and not term_program:
        return "Claude"
    return ""


def popup_duration(config: dict[str, Any], category: str) -> float:
    durations = config.get("popup_durations", {}) or {}
    try:
        return float(durations.get(category, 8))
    except Exception:
        return 8.0


def popup_options(config: dict[str, Any], category: str) -> dict[str, Any]:
    colors = config.get("popup_colors") or {}
    size = config.get("popup_size") or {}
    return {
        "duration": popup_duration(config, category),
        "all_screens": bool(config.get("popup_all_screens", False)),
        "accent": str(colors.get(category) or ""),
        "width": size.get("width", 640),
        "height": size.get("height", 230),
        "button": str(config.get("popup_button") or ""),
        "hint": str(config.get("popup_hint") or ""),
        "position": str(config.get("popup_position") or "center"),
    }


def emit_alert(tool: str, hint: str, payload: dict[str, Any], force: bool = False) -> int:
    config = cfg.load_config()
    platform = get_platform()
    alert = normalize_event(tool, hint, payload, config)
    target = ""
    frontmost = ""
    status = "sent"
    reason = ""
    sound_ok = False
    notification_ok = False
    popup_ok = False

    if not force and not config.get("enabled", True):
        status = "skipped"
        reason = "disabled"
    elif not force and snooze_remaining() > 0:
        status = "skipped"
        reason = "snoozed"
    elif not force and recently_alerted(alert, int(config.get("dedupe_seconds") or 0)):
        status = "skipped"
        reason = "deduped"
    else:
        target = resolve_target_app(tool, config)
        frontmost = platform.frontmost_app()
        if (
            not force
            and config.get("suppress_when_frontmost", True)
            and target
            and frontmost
            and canonical_app(target) == canonical_app(frontmost)
        ):
            status = "skipped"
            reason = "frontmost"
        else:
            if config.get("sound", True):
                sound_name = str(config.get("sounds", {}).get(alert["category"], ""))
                volume = config.get("sound_volume", 1.0)
                sound_ok = platform.play_sound(alert["category"], sound_name, volume=volume)
            if config.get("popup", False):
                popup_ok = platform.popup(
                    alert["category"],
                    alert["title"],
                    alert["message"],
                    alert["subtitle"],
                    popup_options(config, alert["category"]),
                )
            notification_needed = config.get("notifications", True) and (
                not popup_ok or not config.get("popup_replaces_notification", True)
            )
            if notification_needed:
                notification_ok = platform.notify(alert["title"], alert["message"], alert["subtitle"])
            if should_focus(alert["category"], config):
                platform.activate_app(target)
            if not sound_ok and not notification_ok and not popup_ok:
                status = "failed"
                reason = "alert_output_unavailable"

    if config.get("log", True):
        append_log(
            {
                "ts": utc_now(),
                "tool": tool,
                "event": alert["event"],
                "notification_type": alert["notification_type"],
                "category": alert["category"],
                "status": status,
                "reason": reason,
                "title": alert["title"],
                "message": alert["message"],
                "project": alert["project"],
                "tool_name": alert["tool_name"],
                "session_id": alert["session_id"],
                "target_app": target,
                "frontmost_app": frontmost,
                "sound_ok": sound_ok,
                "notification_ok": notification_ok,
                "popup_ok": popup_ok,
                "platform": platform.name,
            }
        )
    return 0


def read_json_stdin(raw: str) -> dict[str, Any]:
    if not raw.strip():
        return {}
    try:
        data = json.loads(raw)
    except Exception:
        return {"hook_event_name": "unknown", "raw_input": raw[:500]}
    return data if isinstance(data, dict) else {"value": data}


def handle_hook(tool: str, hint: str, raw_stdin: str) -> int:
    try:
        payload = read_json_stdin(raw_stdin)
        if is_foreign_devin_hook(tool, payload):
            return 0
        return emit_alert(tool, hint, payload)
    except Exception as exc:
        append_log(
            {
                "ts": utc_now(),
                "tool": tool,
                "event": hint,
                "category": "error",
                "status": "failed",
                "reason": f"exception:{exc.__class__.__name__}",
                "title": "",
                "message": "",
            }
        )
        return 0
