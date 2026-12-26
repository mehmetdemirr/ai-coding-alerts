"""Tests for selective viral-sound downloads and CLI wiring."""

from __future__ import annotations

from pathlib import Path

import pytest

from ai_coding_alerts import cli, viral_sounds
from ai_coding_alerts import config as cfg


class FakeResponse:
    def __init__(self, url: str, data: bytes):
        self.url = url
        self.data = data
        self.headers = {"Content-Length": str(len(data))}

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def geturl(self) -> str:
        return self.url

    def read(self, _size: int = -1) -> bytes:
        return self.data


def fake_urlopen_factory(payload: bytes, seen: list[str]):
    def fake_urlopen(request, timeout):
        assert timeout == 20
        url = request.full_url
        seen.append(url)
        return FakeResponse(url, payload)

    return fake_urlopen


def test_sound_statuses_reflect_downloaded_files(aia_home):
    statuses = viral_sounds.sound_statuses()
    assert len(statuses) >= 10
    assert not any(item["downloaded"] for item in statuses)

    first = statuses[0]
    path = Path(first["path"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"ID3" + b"x" * 200)

    updated = {item["id"]: item for item in viral_sounds.sound_statuses()}
    assert updated[first["id"]]["downloaded"] is True


def test_download_sound_writes_only_selected_file(aia_home, monkeypatch):
    payload = b"ID3" + b"x" * 500
    seen: list[str] = []
    monkeypatch.setattr(viral_sounds, "urlopen", fake_urlopen_factory(payload, seen))

    result = viral_sounds.download_sound("cevap-versene")

    assert result["ok"] is True
    assert result["already_exists"] is False
    path = Path(result["path"])
    assert path.read_bytes() == payload
    assert seen == [viral_sounds.find_sound("cevap-versene")["audio_url"]]
    assert [item.name for item in viral_sounds.sounds_dir().iterdir()] == [path.name]


def test_download_existing_file_does_not_hit_network(aia_home, monkeypatch):
    path = viral_sounds.target_path(viral_sounds.find_sound("cevap-versene"))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"ID3" + b"x" * 200)

    def fail_network(*_args, **_kwargs):
        raise AssertionError("network should not be used for an existing download")

    monkeypatch.setattr(viral_sounds, "urlopen", fail_network)
    result = viral_sounds.download_sound("cevap-versene")
    assert result["already_exists"] is True


def test_download_force_replaces_existing_file(aia_home, monkeypatch):
    path = viral_sounds.target_path(viral_sounds.find_sound("cevap-versene"))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"old")
    payload = b"ID3" + b"y" * 500
    seen: list[str] = []
    monkeypatch.setattr(viral_sounds, "urlopen", fake_urlopen_factory(payload, seen))

    result = viral_sounds.download_sound("cevap-versene", overwrite=True)
    assert result["already_exists"] is False
    assert path.read_bytes() == payload
    assert len(seen) == 1


def test_unknown_sound_id_is_rejected(aia_home):
    with pytest.raises(ValueError, match="unknown viral sound id"):
        viral_sounds.download_sound("does-not-exist")


def test_tiny_download_is_rejected(aia_home, monkeypatch):
    seen: list[str] = []
    monkeypatch.setattr(viral_sounds, "urlopen", fake_urlopen_factory(b"bad", seen))
    with pytest.raises(viral_sounds.ViralSoundDownloadError, match="audio file"):
        viral_sounds.download_sound("cevap-versene")
    assert not list(viral_sounds.sounds_dir().iterdir())


def test_cli_sounds_list_shows_ids(aia_home, capsys):
    assert cli.main(["sounds", "list"]) == 0
    out = capsys.readouterr().out
    assert "cevap-versene" in out
    assert "cs-1-6-hadi-bitiriyoruz" in out
    assert "download only the clips you want" in out


def test_cli_bare_sounds_lists_pack(aia_home, capsys):
    assert cli.main(["sounds"]) == 0
    assert "cevap-versene" in capsys.readouterr().out


def test_cli_install_use_assigns_recommended_category(aia_home, monkeypatch, capsys):
    target = aia_home / "sounds" / "viral-attention-cevap-versene.mp3"

    def fake_download(sound_id, *, overwrite=False, directory=None):
        assert sound_id == "cevap-versene"
        assert overwrite is False
        return {
            "ok": True,
            "id": sound_id,
            "title": "cevap versene",
            "category": "attention",
            "filename": target.name,
            "path": str(target),
            "already_exists": False,
        }

    monkeypatch.setattr(cli.viral_sounds, "download_sound", fake_download)
    assert cli.main(["sounds", "install", "cevap-versene", "--use"]) == 0
    assert cfg.load_config()["sounds"]["attention"] == str(target)
    assert "Set sounds.attention" in capsys.readouterr().out


def test_cli_install_category_override(aia_home, monkeypatch):
    target = aia_home / "sounds" / "viral-attention-cevap-versene.mp3"

    def fake_download(*_args, **_kwargs):
        return {
            "ok": True,
            "id": "cevap-versene",
            "title": "cevap versene",
            "category": "attention",
            "filename": target.name,
            "path": str(target),
            "already_exists": False,
        }

    monkeypatch.setattr(cli.viral_sounds, "download_sound", fake_download)
    assert cli.main(["sounds", "install", "cevap-versene", "--category", "info"]) == 0
    assert cfg.load_config()["sounds"]["info"] == str(target)
    assert cfg.load_config()["sounds"]["attention"] == "Ping"


def test_cli_install_unknown_id_returns_error(aia_home, capsys):
    assert cli.main(["sounds", "install", "missing-id"]) == 2
    err = capsys.readouterr().err
    assert "unknown viral sound id" in err
    assert "sounds list" in err


def test_download_rejects_redirect_to_unrelated_host(aia_home, monkeypatch):
    payload = b"ID3" + b"x" * 500

    class RedirectedResponse(FakeResponse):
        def geturl(self) -> str:
            return "https://evil.example/clip.mp3"

    def fake_urlopen(request, timeout):
        return RedirectedResponse(request.full_url, payload)

    monkeypatch.setattr(viral_sounds, "urlopen", fake_urlopen)
    with pytest.raises(viral_sounds.ViralSoundDownloadError, match=r"soundboard\.pro"):
        viral_sounds.download_sound("cevap-versene")
