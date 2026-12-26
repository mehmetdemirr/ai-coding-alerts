"""Tests for configuration loading, merging and persistence."""

from __future__ import annotations

import json

from ai_coding_alerts import config as cfg


def test_defaults_when_no_file(aia_home):
    config = cfg.load_config()
    assert config["enabled"] is True
    assert config["popup_durations"]["attention"] == 0
    assert config["sounds"]["attention"] == "Ping"


def test_deep_merge_preserves_nested_defaults(aia_home):
    cfg.config_path().parent.mkdir(parents=True, exist_ok=True)
    cfg.config_path().write_text(json.dumps({"popup_durations": {"attention": 5}}))
    config = cfg.load_config()
    # user override wins
    assert config["popup_durations"]["attention"] == 5
    # other nested keys keep defaults
    assert config["popup_durations"]["complete"] == 6
    assert config["popup_durations"]["info"] == 8


def test_deep_merge_dicts():
    result = cfg.deep_merge({"a": {"x": 1, "y": 2}, "b": 3}, {"a": {"x": 9}})
    assert result == {"a": {"x": 9, "y": 2}, "b": 3}


def test_deep_merge_override_scalar_replaces_dict():
    result = cfg.deep_merge({"a": {"x": 1}}, {"a": 5})
    assert result == {"a": 5}


def test_corrupt_config_falls_back_to_defaults(aia_home):
    cfg.config_path().parent.mkdir(parents=True, exist_ok=True)
    cfg.config_path().write_text("{ not json !!")
    config = cfg.load_config()
    assert config["enabled"] is True


def test_save_and_reload_roundtrip(aia_home):
    data = cfg.load_config()
    data["dedupe_seconds"] = 7
    cfg.save_config(data)
    reloaded = cfg.load_config()
    assert reloaded["dedupe_seconds"] == 7


def test_set_config_value_dotted(aia_home):
    cfg.set_config_value("popup_colors.attention", '"#ff0066"')
    config = cfg.load_config()
    assert config["popup_colors"]["attention"] == "#ff0066"
    # siblings preserved via defaults merge
    assert "complete" in config["popup_colors"]


def test_set_config_value_parses_json_types(aia_home):
    cfg.set_config_value("popup", "false")
    cfg.set_config_value("dedupe_seconds", "9")
    config = cfg.load_config()
    assert config["popup"] is False
    assert config["dedupe_seconds"] == 9


def test_set_config_value_plain_string(aia_home):
    cfg.set_config_value("popup_button", "Got it")
    config = cfg.load_config()
    assert config["popup_button"] == "Got it"


def test_data_dir_env_override(tmp_path, monkeypatch):
    monkeypatch.setenv("AI_ALERTS_HOME", str(tmp_path / "custom"))
    assert cfg.data_dir() == tmp_path / "custom"


def test_all_ui_toggle_keys_are_settable():
    """The panel's POST /api/config whitelist is DEFAULT_CONFIG; every toggle
    the UI renders must survive it (regression: silent drops)."""
    from ai_coding_alerts.config import DEFAULT_CONFIG

    for key in [
        "enabled",
        "sound",
        "notifications",
        "popup",
        "focus_attention",
        "focus_complete",
        "suppress_when_frontmost",
        "include_details",
        "popup_all_screens",
    ]:
        assert key in DEFAULT_CONFIG


def test_load_config_does_not_share_mutable_defaults(aia_home):
    first = cfg.load_config()
    first["sounds"]["attention"] = "mutated"
    first["popup_durations"]["attention"] = 99
    second = cfg.load_config()
    assert second["sounds"]["attention"] == "Ping"
    assert second["popup_durations"]["attention"] == 0
    assert cfg.DEFAULT_CONFIG["sounds"]["attention"] == "Ping"


def test_atomic_write_text_replaces_file_without_temp_leftovers(aia_home):
    path = cfg.state_path()
    cfg.atomic_write_text(path, "first")
    cfg.atomic_write_text(path, "second")
    assert path.read_text(encoding="utf-8") == "second"
    assert [item.name for item in path.parent.iterdir()] == [path.name]
