"""Tests for hook installation: merge behavior, idempotency, uninstall."""

from __future__ import annotations

import json
import os
import shlex
import shutil
import subprocess
from pathlib import Path

import pytest

from ai_coding_alerts import installer


@pytest.fixture()
def tool_configs(tmp_path, monkeypatch):
    """Point every tool config path into a temp directory."""
    paths = {
        "devin": tmp_path / "devin" / "config.json",
        "claude": tmp_path / "claude" / "settings.json",
        "codex": tmp_path / "codex" / "hooks.json",
    }
    for tool, path in paths.items():
        monkeypatch.setitem(installer.TOOL_SPECS[tool], "config_path", lambda p=path: p)
    # compiling the Swift popup takes seconds — never do it in unit tests
    monkeypatch.setattr(installer, "compile_macos_popup", lambda: {"compiled": False, "reason": "test"})
    return paths


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2))


def read(path):
    return json.loads(path.read_text())


def test_install_creates_hooks_from_scratch(tool_configs, aia_home):
    results = {r["tool"]: r for r in installer.install(["devin", "claude", "codex"])}
    for tool in ("devin", "claude", "codex"):
        assert results[tool]["added"] >= 1
        data = read(tool_configs[tool])
        assert "hooks" in data
    devin = read(tool_configs["devin"])
    assert set(devin["hooks"]) == {"PermissionRequest", "PreToolUse", "Stop"}
    assert devin["hooks"]["PreToolUse"][0]["matcher"] == "^ask_user_question$"
    claude = read(tool_configs["claude"])
    assert set(claude["hooks"]) == {"PermissionRequest", "Notification", "Stop"}
    notification = claude["hooks"]["Notification"][0]
    assert "agent_needs_input" in notification["matcher"]


def test_install_preserves_existing_keys(tool_configs, aia_home):
    write(tool_configs["devin"], {"version": 1, "local_tools_approval_mode": "bypass"})
    write(tool_configs["claude"], {"permissions": {"allow": ["mcp__x"]}, "effortLevel": "medium"})
    installer.install(["devin", "claude"])
    assert read(tool_configs["devin"])["local_tools_approval_mode"] == "bypass"
    claude = read(tool_configs["claude"])
    assert claude["effortLevel"] == "medium"
    assert claude["permissions"] == {"allow": ["mcp__x"]}


def test_install_preserves_user_hooks(tool_configs, aia_home):
    write(
        tool_configs["devin"],
        {
            "hooks": {
                "PermissionRequest": [
                    {"hooks": [{"type": "command", "command": "echo user-hook"}]}
                ]
            }
        },
    )
    installer.install(["devin"])
    entries = read(tool_configs["devin"])["hooks"]["PermissionRequest"]
    commands = [e["hooks"][0]["command"] for e in entries]
    assert any("user-hook" in c for c in commands)
    assert any("ai-alerts" in c or "ai_coding_alerts" in c for c in commands)


def test_install_is_idempotent(tool_configs, aia_home):
    write(
        tool_configs["devin"],
        {"hooks": {"PermissionRequest": [{"hooks": [{"type": "command", "command": "echo keepme"}]}]}},
    )
    installer.install(["devin"])
    installer.install(["devin"])
    entries = read(tool_configs["devin"])["hooks"]["PermissionRequest"]
    our_hooks = [e for e in entries if installer.is_our_hook(e)]
    assert len(our_hooks) == 1, "duplicate hooks after reinstall"
    assert len(entries) == 2  # user hook + ours


def test_install_replaces_legacy_alert_py_hooks(tool_configs, aia_home):
    legacy = "/usr/bin/nohup /usr/bin/python3 /Users/x/.config/ai-coding-alerts/alert.py __stdin_worker__ devin Stop &"
    write(tool_configs["devin"], {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": legacy}]}]}})
    installer.install(["devin"])
    entries = read(tool_configs["devin"])["hooks"]["Stop"]
    assert len(entries) == 1
    assert "alert.py" not in entries[0]["hooks"][0]["command"]


def test_backup_created(tool_configs, aia_home):
    write(tool_configs["devin"], {"version": 1})
    result = next(r for r in installer.install(["devin"]) if r["tool"] == "devin")
    assert result["backup"], "no backup path reported"


def test_uninstall_removes_only_our_hooks(tool_configs, aia_home):
    write(
        tool_configs["claude"],
        {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "echo user"}]}]}},
    )
    installer.install(["claude"])
    installer.uninstall(["claude"])
    data = read(tool_configs["claude"])
    stop_entries = data.get("hooks", {}).get("Stop", [])
    commands = [e["hooks"][0]["command"] for e in stop_entries]
    assert any("user" in c for c in commands)
    assert not any("ai-alerts" in c for c in commands)
    # permission/notification events are gone entirely (they only had our hooks)
    assert "PermissionRequest" not in data.get("hooks", {})
    assert "Notification" not in data.get("hooks", {})


def test_uninstall_drops_empty_hooks_key(tool_configs, aia_home):
    installer.install(["codex"])
    installer.uninstall(["codex"])
    data = read(tool_configs["codex"])
    assert "hooks" not in data or not data["hooks"]


def test_hooks_status(tool_configs, aia_home):
    assert installer.hooks_status("devin")["installed"] is False
    installer.install(["devin"])
    status = installer.hooks_status("devin")
    assert status["installed"] is True
    assert "PermissionRequest" in status["events"]


def test_hook_command_contains_tool_and_event():
    command = installer.hook_command("claude", "Stop")
    assert "claude" in command and "Stop" in command


def test_corrupt_existing_config_recovered(tool_configs, aia_home):
    tool_configs["devin"].parent.mkdir(parents=True, exist_ok=True)
    tool_configs["devin"].write_text("{ broken json")
    # must not raise; broken content treated as empty config
    installer.install(["devin"])
    data = read(tool_configs["devin"])
    assert "hooks" in data


def install_script_prefix(tmp_path):
    script = Path(__file__).resolve().parents[1] / "install.sh"
    prefix = script.read_text().split("\nmain() {", 1)[0]
    target = tmp_path / "install-functions.sh"
    target.write_text(prefix)
    return target


def fake_git_tags(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake_git = bin_dir / "git"
    fake_git.write_text(
        "#!/bin/sh\n"
        "cat <<'EOF'\n"
        "aaa refs/tags/v0.5.3\n"
        "bbb refs/tags/v0.6.0\n"
        "ccc refs/tags/v0.6.0^{}\n"
        "ddd refs/tags/v0.9.2\n"
        "eee refs/tags/v0.10.0\n"
        "fff refs/tags/v0.10.0^{}\n"
        "EOF\n"
    )
    fake_git.chmod(0o755)
    env = os.environ.copy()
    env["PATH"] = str(bin_dir) + os.pathsep + env.get("PATH", "")
    return env


def run_install_function(tmp_path, command):
    functions = install_script_prefix(tmp_path)
    env = fake_git_tags(tmp_path)
    shell_command = f". {shlex.quote(str(functions))}; {command}"
    return subprocess.run(
        ["sh", "-c", shell_command],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.skipif(os.name != "posix" or shutil.which("sh") is None, reason="POSIX shell required")
def test_install_script_selects_highest_stable_tag(tmp_path):
    result = run_install_function(tmp_path, "latest_release_tag python3")
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "v0.10.0"


@pytest.mark.skipif(os.name != "posix" or shutil.which("sh") is None, reason="POSIX shell required")
def test_install_script_ref_override_wins(tmp_path):
    result = run_install_function(tmp_path, "AI_ALERTS_REF=main; resolve_ref python3")
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "main"
