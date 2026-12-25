"""Shared pytest fixtures."""

from __future__ import annotations

import pytest


@pytest.fixture()
def aia_home(tmp_path, monkeypatch):
    """Redirect the ai-coding-alerts data dir into a temp folder."""
    home = tmp_path / "aia-data"
    monkeypatch.setenv("AI_ALERTS_HOME", str(home))
    return home


@pytest.fixture()
def fake_home(tmp_path, monkeypatch):
    """Redirect Path.home() lookups via the HOME/USERPROFILE env vars."""
    home = tmp_path / "userhome"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("HOMEDRIVE", "")
    monkeypatch.setenv("HOMEPATH", "")
    return home
