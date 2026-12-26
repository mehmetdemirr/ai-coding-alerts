"""Curated viral sound metadata and selective downloads.

The repository ships metadata only. Users explicitly download individual clips
from their original sources; no audio is fetched unless they choose a sound.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import tempfile
from importlib.resources import files
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from . import __version__
from . import config as cfg

MAX_DOWNLOAD_BYTES = 15 * 1024 * 1024
AUDIO_EXTENSIONS = {".mp3", ".wav", ".aiff", ".aif", ".m4a", ".ogg", ".flac"}


class ViralSoundDownloadError(Exception):
    """A selected viral sound could not be downloaded safely."""


def sounds_dir() -> Path:
    path = cfg.data_dir() / "sounds"
    path.mkdir(parents=True, exist_ok=True)
    return path


def sanitize_filename(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(name).name)
    cleaned = re.sub(r"_{2,}", "_", cleaned)
    cleaned = cleaned.replace("_.", ".").strip("_")
    return cleaned[:80] or "sound"


def load_pack() -> dict[str, Any]:
    resource = files("ai_coding_alerts").joinpath("assets/viral-sounds.json")
    data = json.loads(resource.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("sounds"), list):
        raise ViralSoundDownloadError("bundled viral sound metadata is invalid")
    return data


def list_sounds() -> list[dict[str, Any]]:
    return list(load_pack()["sounds"])


def find_sound(sound_id: str) -> dict[str, Any]:
    for sound in list_sounds():
        if sound.get("id") == sound_id:
            return sound
    raise ValueError(f"unknown viral sound id: {sound_id}")


def target_path(sound: dict[str, Any], directory: Path | None = None) -> Path:
    filename = sanitize_filename(str(sound.get("suggested_filename") or f"{sound.get('id')}.mp3"))
    if Path(filename).suffix.lower() not in AUDIO_EXTENSIONS:
        raise ViralSoundDownloadError(f"unsupported viral sound filename: {filename}")
    return (directory or sounds_dir()) / filename


def sound_statuses() -> list[dict[str, Any]]:
    result = []
    for sound in list_sounds():
        path = target_path(sound)
        result.append(
            {
                "id": sound["id"],
                "title": sound["title"],
                "category": sound["category"],
                "duration_seconds": sound["duration_seconds"],
                "source_page": sound["source_page"],
                "suggested_filename": sound["suggested_filename"],
                "path": str(path),
                "downloaded": path.is_file(),
            }
        )
    return result


def _validate_url(url: str) -> None:
    parsed = urlparse(url)
    host = parsed.hostname or ""
    if parsed.scheme != "https" or not parsed.netloc:
        raise ViralSoundDownloadError("viral sound URL must be HTTPS")
    if host != "soundboard.pro" and not host.endswith(".soundboard.pro"):
        raise ViralSoundDownloadError("viral sound URL must stay on soundboard.pro")


def _fetch(url: str) -> bytes:
    _validate_url(url)
    request = Request(  # noqa: S310 - scheme and host are validated before use
        url,
        headers={
            "User-Agent": f"ai-coding-alerts/{__version__}",
            "Accept": "audio/*,*/*;q=0.8",
        },
    )
    try:
        with urlopen(request, timeout=20) as response:  # noqa: S310 - URL comes from bundled curated metadata
            final_url = response.geturl()
            _validate_url(final_url)
            try:
                length = int(response.headers.get("Content-Length") or 0)
            except ValueError:
                length = 0
            if length > MAX_DOWNLOAD_BYTES:
                raise ViralSoundDownloadError("sound download is too large")
            data = response.read(MAX_DOWNLOAD_BYTES + 1)
    except ViralSoundDownloadError:
        raise
    except (HTTPError, URLError, TimeoutError, OSError) as exc:
        raise ViralSoundDownloadError(f"download failed: {exc}") from exc
    if len(data) > MAX_DOWNLOAD_BYTES:
        raise ViralSoundDownloadError("sound download is too large")
    if len(data) < 100:
        raise ViralSoundDownloadError("download did not look like an audio file")
    return data


def download_sound(sound_id: str, *, overwrite: bool = False, directory: Path | None = None) -> dict[str, Any]:
    """Download one user-selected curated sound and return its local status."""
    sound = find_sound(sound_id)
    destination = target_path(sound, directory)
    result: dict[str, Any] = {
        "ok": True,
        "id": sound["id"],
        "title": sound["title"],
        "category": sound["category"],
        "filename": destination.name,
        "path": str(destination),
        "already_exists": False,
    }
    if destination.exists() and not overwrite:
        result["already_exists"] = True
        return result

    data = _fetch(str(sound["audio_url"]))
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp_name = ""
    try:
        with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as temp:
            temp.write(data)
            temp_name = temp.name
        with contextlib.suppress(OSError):
            os.chmod(temp_name, 0o600)
        os.replace(temp_name, destination)
    finally:
        if temp_name:
            with contextlib.suppress(FileNotFoundError):
                os.unlink(temp_name)
    return result
