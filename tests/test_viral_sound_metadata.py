"""Validate the metadata-only Turkish viral sound pack."""

from __future__ import annotations

import json
import re
from importlib.resources import files
from pathlib import Path
from urllib.parse import urlparse

import pytest

CATEGORIES = {"attention", "complete", "info"}
REQUIRED_SOUND_KEYS = {
    "id",
    "title",
    "category",
    "duration_seconds",
    "source_page",
    "audio_url",
    "suggested_filename",
    "why_it_fits",
    "rights",
}


@pytest.fixture(scope="module")
def pack():
    asset = files("ai_coding_alerts").joinpath("assets/viral-sounds.json")
    return json.loads(asset.read_text(encoding="utf-8"))


def test_pack_is_metadata_only(pack):
    assert pack["schema_version"] == 1
    assert pack["distribution"]["metadata_only"] is True
    assert pack["distribution"]["audio_files_in_repository"] is False
    assert "does not vendor" in pack["distribution"]["reason"]


def test_sound_entries_are_well_formed(pack):
    sounds = pack["sounds"]
    assert len(sounds) >= 10
    assert len({sound["id"] for sound in sounds}) == len(sounds)
    assert len({sound["suggested_filename"] for sound in sounds}) == len(sounds)

    for sound in sounds:
        assert sound.keys() >= REQUIRED_SOUND_KEYS
        assert re.fullmatch(r"[a-z0-9][a-z0-9-]*", sound["id"])
        assert sound["category"] in CATEGORIES
        assert sound["duration_seconds"] > 0
        assert sound["suggested_filename"].startswith(f"viral-{sound['category']}-")
        assert sound["suggested_filename"].endswith(".mp3")
        for key in ("source_page", "audio_url"):
            parsed = urlparse(sound[key])
            assert parsed.scheme == "https"
            assert parsed.netloc.endswith("soundboard.pro")
        assert sound["audio_url"].endswith(".mp3")


def test_recommended_mapping_points_at_valid_sounds(pack):
    by_id = {sound["id"]: sound for sound in pack["sounds"]}
    assert set(pack["recommended_mapping"]) == CATEGORIES
    for category, sound_id in pack["recommended_mapping"].items():
        assert sound_id in by_id
        assert by_id[sound_id]["category"] == category


def test_config_example_uses_recommended_filenames(pack):
    by_id = {sound["id"]: sound for sound in pack["sounds"]}
    example = pack["install"]["config_example"]["sounds"]
    for category, sound_id in pack["recommended_mapping"].items():
        filename = by_id[sound_id]["suggested_filename"]
        assert example[category].endswith("/" + filename)


def test_every_source_page_is_documented(pack):
    doc = Path("docs/viral-sounds.md").read_text(encoding="utf-8")
    for sound in pack["sounds"]:
        assert sound["source_page"] in doc
        assert sound["suggested_filename"] in doc


def test_no_viral_audio_files_are_vendored():
    asset_dir = Path("src/ai_coding_alerts/assets")
    assert not list(asset_dir.glob("viral-*.mp3"))
    assert not list(asset_dir.glob("*.wav"))


def test_selective_install_commands_are_documented(pack):
    cli = pack["install"]["cli"]
    assert cli["list"] == "ai-alerts sounds list"
    assert "<sound-id>" in cli["download_one"]
    assert "--use" in cli["download_and_activate"]
    assert any("no bulk" in step for step in pack["install"]["steps"])
