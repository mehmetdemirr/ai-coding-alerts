"""Tests for platform adapter helpers (no real alerts fired)."""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
from types import SimpleNamespace

import pytest


@pytest.mark.skipif(sys.platform != "darwin", reason="macOS only")
def test_resolve_sound_path_system_name():
    from ai_coding_alerts.platforms.macos import resolve_sound_path

    path = resolve_sound_path("Ping")
    assert path is not None and path.exists()


@pytest.mark.skipif(sys.platform != "darwin", reason="macOS only")
def test_resolve_sound_path_file_path(tmp_path):
    from ai_coding_alerts.platforms.macos import resolve_sound_path

    audio = tmp_path / "custom.mp3"
    audio.write_bytes(b"x")
    assert resolve_sound_path(str(audio)) == audio
    assert resolve_sound_path(str(tmp_path / "missing.mp3")) is None


@pytest.mark.skipif(sys.platform != "darwin", reason="macOS only")
def test_resolve_sound_path_unknown():
    from ai_coding_alerts.platforms.macos import resolve_sound_path

    assert resolve_sound_path("NoSuchSoundNameEver") is None


def test_linux_custom_sound_resolution(tmp_path):
    from ai_coding_alerts.platforms.linux import resolve_custom_sound

    audio = tmp_path / "x.wav"
    audio.write_bytes(b"x")
    assert resolve_custom_sound(str(audio)) == audio
    assert resolve_custom_sound("Ping") is None  # bare names are not custom paths
    assert resolve_custom_sound("") is None


def test_tk_popup_command_includes_customization():
    from ai_coding_alerts.platforms.tkpopup import tk_popup_command

    command = tk_popup_command(
        "attention",
        "t",
        "m",
        "s",
        {"duration": 5, "accent": "#ff0000", "width": 800, "height": 300, "position": "top"},
    )
    assert command is not None
    joined = " ".join(command)
    assert "--accent" in joined and "#ff0000" in joined
    assert "--position" in joined and "top" in joined
    assert "800" in joined


def test_tk_popup_command_position_omitted_when_center():
    from ai_coding_alerts.platforms.tkpopup import tk_popup_command

    command = tk_popup_command("info", "t", "m", "s", {"duration": 5, "position": "center"})
    assert command is not None
    assert "--position" not in " ".join(command)


def write_popup_pid(pid=1234):
    from ai_coding_alerts import config as cfg

    cfg.popup_pid_path().parent.mkdir(parents=True, exist_ok=True)
    cfg.popup_pid_path().write_text(str(pid))
    return cfg.popup_pid_path()


def test_linux_popup_process_detection():
    from ai_coding_alerts.platforms.linux import LinuxPlatform

    platform = LinuxPlatform()
    assert platform._is_popup_process(["/usr/bin/zenity", "--info"]) is True
    assert platform._is_popup_process(["/usr/bin/timeout", "5", "/usr/bin/zenity", "--info"]) is True
    assert platform._is_popup_process(["python3", "/opt/ai-coding-alerts/tk_popup.py", "--kind", "info"]) is True
    assert platform._is_popup_process(["/usr/bin/python3", "/opt/unrelated.py"]) is False
    assert platform._is_popup_process(["/usr/bin/bash", "zenity"]) is False


def test_linux_popup_kill_rejects_unrelated_process(aia_home, monkeypatch):
    from ai_coding_alerts import config as cfg
    from ai_coding_alerts.platforms.linux import LinuxPlatform

    pid_path = write_popup_pid()
    kills = []
    monkeypatch.setattr(LinuxPlatform, "_process_argv", lambda self, pid: ["/usr/bin/python3", "/opt/other.py"])
    monkeypatch.setattr(os, "kill", lambda pid, sig: kills.append((pid, sig)))

    LinuxPlatform().stop_popup()

    assert kills == []
    assert pid_path.exists()
    assert cfg.popup_pid_path().exists()


def test_linux_popup_kill_allows_tk_popup(aia_home, monkeypatch):
    from ai_coding_alerts.platforms.linux import LinuxPlatform

    pid_path = write_popup_pid()
    kills = []
    monkeypatch.setattr(
        LinuxPlatform,
        "_process_argv",
        lambda self, pid: ["python3", "/opt/ai-coding-alerts/tk_popup.py"],
    )
    monkeypatch.setattr(os, "kill", lambda pid, sig: kills.append((pid, sig)))

    LinuxPlatform().stop_popup()

    assert kills == [(1234, signal.SIGTERM)]
    assert not pid_path.exists()


def test_windows_popup_kill_rejects_unrelated_process(aia_home, monkeypatch):
    from ai_coding_alerts.platforms import windows

    pid_path = write_popup_pid()
    calls = []
    monkeypatch.setattr(
        windows,
        "powershell",
        lambda script, timeout=5: SimpleNamespace(returncode=0, stdout=b"C:/python/python.exe C:/other.py"),
    )
    monkeypatch.setattr(subprocess, "run", lambda *args, **kwargs: calls.append(args[0]))

    windows.WindowsPlatform().stop_popup()

    assert calls == []
    assert pid_path.exists()


def test_windows_popup_kill_allows_tk_popup(aia_home, monkeypatch):
    from ai_coding_alerts.platforms import windows

    pid_path = write_popup_pid()
    calls = []
    monkeypatch.setattr(
        windows,
        "powershell",
        lambda script, timeout=5: SimpleNamespace(returncode=0, stdout=b"C:/python/python.exe C:/app/tk_popup.py"),
    )
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *args, **kwargs: calls.append(args[0]) or SimpleNamespace(returncode=0),
    )

    windows.WindowsPlatform().stop_popup()

    assert calls == [["taskkill", "/PID", "1234", "/F"]]
    assert not pid_path.exists()


def test_windows_custom_sound_path_is_python_quoted(tmp_path, monkeypatch):
    from ai_coding_alerts.platforms import windows

    audio = tmp_path / "it's a custom sound.wav"
    audio.write_bytes(b"x")
    commands = []
    monkeypatch.setattr(windows, "spawn_detached", lambda command: commands.append(command) or SimpleNamespace())

    assert windows.WindowsPlatform().play_sound("attention", str(audio)) is True

    code = commands[0][2]
    compile(code, "<generated>", "exec")
    assert json.dumps(str(audio)) in code
