"""Tests for platform adapter helpers (no real alerts fired)."""

from __future__ import annotations

import sys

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
        "attention", "t", "m", "s",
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
