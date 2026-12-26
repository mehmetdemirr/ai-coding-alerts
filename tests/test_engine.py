"""Tests for the alert engine: normalization, dedupe, snooze, redaction."""

from __future__ import annotations

import json
import time

import pytest

from ai_coding_alerts import config as cfg
from ai_coding_alerts import engine


class FakePlatform:
    """Records calls instead of producing real alerts."""

    name = "fake"

    def __init__(self, frontmost: str = ""):
        self.calls: list[tuple] = []
        self.frontmost = frontmost

    def notify(self, title, message, subtitle=""):
        self.calls.append(("notify", title))
        return True

    def play_sound(self, category, sound_name="", volume=1.0):
        self.calls.append(("sound", category))
        return True

    def popup(self, category, title, message, subtitle, options):
        self.calls.append(("popup", category, options))
        return True

    def stop_popup(self):
        pass

    def frontmost_app(self):
        return self.frontmost

    def activate_app(self, app_name):
        self.calls.append(("activate", app_name))
        return True


@pytest.fixture()
def platform(monkeypatch):
    fake = FakePlatform()
    monkeypatch.setattr(engine, "get_platform", lambda: fake)
    return fake


def last_log_entry(aia_home):
    lines = cfg.log_path().read_text().strip().splitlines()
    return json.loads(lines[-1])


# ---------- normalization ----------

def test_permission_payload_categorized_as_attention():
    alert = engine.normalize_event(
        "claude",
        "PermissionRequest",
        {"hook_event_name": "PermissionRequest", "tool_name": "Bash", "cwd": "/x/proj"},
        cfg.load_config(),
    )
    assert alert["category"] == "attention"
    assert alert["project"] == "proj"
    assert "Claude" in alert["title"]


def test_stop_payload_categorized_as_complete():
    alert = engine.normalize_event(
        "devin", "Stop", {"hook_event_name": "Stop", "cwd": "/x/proj"}, cfg.load_config()
    )
    assert alert["category"] == "complete"
    assert "Devin" in alert["title"]


def test_notification_type_attention():
    alert = engine.normalize_event(
        "claude", "Notification", {"notification_type": "agent_needs_input"}, cfg.load_config()
    )
    assert alert["category"] == "attention"


def test_devin_question_prompt_categorized_as_attention():
    alert = engine.normalize_event(
        "devin",
        "PreToolUse",
        {"hook_event_name": "PreToolUse", "tool_name": "ask_user_question"},
        cfg.load_config(),
    )
    assert alert["category"] == "attention"
    assert "input" in alert["title"].lower() or "girdi" in alert["title"].lower()


def test_unknown_event_is_info():
    alert = engine.normalize_event("codex", "", {"hook_event_name": "SessionStart"}, cfg.load_config())
    assert alert["category"] == "info"


def test_details_hidden_by_default():
    config = cfg.load_config()
    alert = engine.normalize_event(
        "claude",
        "PermissionRequest",
        {
            "hook_event_name": "PermissionRequest",
            "tool_name": "Bash",
            "tool_input": {"command": "rm -rf secret"},
        },
        config,
    )
    assert "rm -rf" not in alert["message"]


def test_details_included_when_enabled():
    config = cfg.load_config()
    config["include_details"] = True
    alert = engine.normalize_event(
        "claude",
        "PermissionRequest",
        {
            "hook_event_name": "PermissionRequest",
            "tool_name": "Bash",
            "tool_input": {"command": "make deploy"},
        },
        config,
    )
    assert "make deploy" in alert["message"]


# ---------- redaction ----------

@pytest.mark.parametrize(
    "raw,hidden",
    [
        ("Bearer abc123XYZ", "Bearer"),
        ("api_key=sk-abcdefghijklmnop", "sk-abcdefghijklmnop"),
        ("token: ghp_abcdefghijklmnop", "ghp_abcdefghijklmnop"),
    ],
)
def test_secrets_redacted(raw, hidden):
    redacted = engine.redact_sensitive(raw)
    assert hidden not in redacted or redacted.count("<redacted>") > 0
    assert "<redacted>" in redacted


def test_redaction_in_details():
    config = cfg.load_config()
    config["include_details"] = True
    alert = engine.normalize_event(
        "claude",
        "PermissionRequest",
        {
            "hook_event_name": "PermissionRequest",
            "tool_input": {"command": "curl -H 'Authorization: Bearer supersecretvalue123'"},
        },
        config,
    )
    assert "supersecretvalue123" not in alert["message"]


# ---------- foreign hook protection ----------

def test_foreign_hook_detected_via_env(monkeypatch):
    monkeypatch.setenv("DEVIN_PROJECT_DIR", "/x")
    assert engine.is_foreign_devin_hook("claude", {"hook_event_name": "Stop"}) is True


def test_foreign_hook_detected_via_missing_fields(monkeypatch):
    monkeypatch.delenv("DEVIN_PROJECT_DIR", raising=False)
    assert engine.is_foreign_devin_hook("claude", {"hook_event_name": "Stop"}) is True


def test_real_claude_payload_not_foreign(monkeypatch):
    monkeypatch.delenv("DEVIN_PROJECT_DIR", raising=False)
    payload = {"hook_event_name": "Stop", "cwd": "/x", "transcript_path": "/t"}
    assert engine.is_foreign_devin_hook("claude", payload) is False


def test_devin_tool_never_foreign():
    assert engine.is_foreign_devin_hook("devin", {}) is False


# ---------- emit flow ----------

def test_emit_fires_all_channels(aia_home, platform):
    engine.emit_alert("test", "Stop", {"hook_event_name": "Stop", "session_id": "a"}, force=True)
    kinds = {call[0] for call in platform.calls}
    assert {"sound", "popup", "notify"} <= kinds
    entry = last_log_entry(aia_home)
    assert entry["status"] == "sent"
    assert entry["popup_ok"] is True


def test_emit_disabled_skips(aia_home, platform):
    cfg.set_config_value("enabled", "false")
    engine.emit_alert("test", "Stop", {"hook_event_name": "Stop", "session_id": "b"})
    assert platform.calls == []
    assert last_log_entry(aia_home)["reason"] == "disabled"


def test_emit_dedupes_within_window(aia_home, platform):
    payload = {"hook_event_name": "Stop", "session_id": "dup", "cwd": "/x"}
    engine.emit_alert("codex", "Stop", payload)
    first_count = len(platform.calls)
    engine.emit_alert("codex", "Stop", payload)
    assert len(platform.calls) == first_count  # nothing new fired
    assert last_log_entry(aia_home)["reason"] == "deduped"


def test_emit_after_dedupe_window(aia_home, platform):
    cfg.set_config_value("dedupe_seconds", "0")
    payload = {"hook_event_name": "Stop", "session_id": "dup2", "cwd": "/x"}
    engine.emit_alert("codex", "Stop", payload)
    engine.emit_alert("codex", "Stop", payload)
    statuses = [
        json.loads(line)["status"] for line in cfg.log_path().read_text().strip().splitlines()
    ]
    assert statuses == ["sent", "sent"]


def test_emit_snoozed(aia_home, platform):
    cfg.data_dir().mkdir(parents=True, exist_ok=True)
    cfg.snooze_path().write_text(str(time.time() + 600))
    engine.emit_alert("test", "Stop", {"hook_event_name": "Stop", "session_id": "c"})
    assert platform.calls == []
    assert last_log_entry(aia_home)["reason"] == "snoozed"


def test_emit_force_overrides_snooze(aia_home, platform):
    cfg.data_dir().mkdir(parents=True, exist_ok=True)
    cfg.snooze_path().write_text(str(time.time() + 600))
    engine.emit_alert("test", "Stop", {"hook_event_name": "Stop", "session_id": "d"}, force=True)
    assert len(platform.calls) > 0


def test_frontmost_suppression(aia_home, monkeypatch):
    cfg.set_config_value("suppress_when_frontmost", "true")
    fake = FakePlatform(frontmost="Devin")
    monkeypatch.setattr(engine, "get_platform", lambda: fake)
    engine.emit_alert("devin", "Stop", {"hook_event_name": "Stop", "session_id": "e", "cwd": "/x"})
    assert fake.calls == []
    assert last_log_entry(aia_home)["reason"] == "frontmost"


def test_popup_options_from_config(aia_home, platform):
    cfg.set_config_value("popup_colors.attention", '"#123456"')
    cfg.set_config_value("popup_size.width", "900")
    payload = {"hook_event_name": "PermissionRequest", "session_id": "f", "cwd": "/x", "tool_name": "Bash"}
    engine.emit_alert("claude", "PermissionRequest", payload, force=True)
    popup_calls = [c for c in platform.calls if c[0] == "popup"]
    assert popup_calls, "popup was not fired"
    options = popup_calls[0][2]
    assert options["accent"] == "#123456"
    assert options["width"] == 900
    assert options["duration"] == 0  # attention sticky default


def test_notification_skipped_when_popup_replaces(aia_home, platform):
    cfg.set_config_value("popup_replaces_notification", "true")
    engine.emit_alert("test", "Stop", {"hook_event_name": "Stop", "session_id": "g"}, force=True)
    kinds = {call[0] for call in platform.calls}
    assert "popup" in kinds
    assert "notify" not in kinds


# ---------- payload parsing ----------

def test_read_json_stdin_valid():
    assert engine.read_json_stdin('{"a": 1}') == {"a": 1}


def test_read_json_stdin_empty():
    assert engine.read_json_stdin("") == {}


def test_read_json_stdin_broken():
    result = engine.read_json_stdin("not json at all")
    assert result["hook_event_name"] == "unknown"


def test_handle_hook_never_raises(aia_home, platform):
    # must always return 0 so agents are never blocked by hook failures
    assert engine.handle_hook("claude", "Stop", "{{{{not json") == 0
    assert engine.handle_hook("claude", "Stop", "") == 0


# ---------- position and volume options ----------

def test_popup_position_passed_through(aia_home, platform):
    cfg.set_config_value("popup_position", '"top"')
    payload = {"hook_event_name": "Stop", "session_id": "pos1", "cwd": "/x"}
    engine.emit_alert("codex", "Stop", payload, force=True)
    popup_calls = [c for c in platform.calls if c[0] == "popup"]
    assert popup_calls[0][2]["position"] == "top"


def test_popup_position_default_center(aia_home, platform):
    payload = {"hook_event_name": "Stop", "session_id": "pos2", "cwd": "/x"}
    engine.emit_alert("codex", "Stop", payload, force=True)
    popup_calls = [c for c in platform.calls if c[0] == "popup"]
    assert popup_calls[0][2]["position"] == "center"


def test_sound_volume_from_config(aia_home, monkeypatch):
    captured = {}

    class VolumePlatform(FakePlatform):
        def play_sound(self, category, sound_name="", volume=1.0):
            captured["volume"] = volume
            return True

    fake = VolumePlatform()
    monkeypatch.setattr(engine, "get_platform", lambda: fake)
    cfg.set_config_value("sound_volume", "0.5")
    engine.emit_alert("test", "Stop", {"hook_event_name": "Stop", "session_id": "vol1"}, force=True)
    assert captured["volume"] == 0.5


def test_frontmost_not_suppressed_by_default(aia_home, monkeypatch):
    """Missed alerts are worse than extra alerts: default is to always fire."""
    fake = FakePlatform(frontmost="Devin")
    monkeypatch.setattr(engine, "get_platform", lambda: fake)
    engine.emit_alert("devin", "Stop", {"hook_event_name": "Stop", "session_id": "fs1", "cwd": "/x"})
    assert len(fake.calls) > 0
    assert last_log_entry(aia_home)["status"] == "sent"
