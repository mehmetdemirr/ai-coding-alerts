"""Guardrails against README/package/changelog release drift."""

from __future__ import annotations

import re
from pathlib import Path

from ai_coding_alerts import __version__

ROOT = Path(__file__).resolve().parents[1]


def test_package_version_is_single_sourced():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'^version = "([^"]+)"', pyproject, re.MULTILINE)
    assert match is not None
    assert match.group(1) == __version__


def test_readmes_pin_the_current_release():
    readmes = sorted(ROOT.glob("README*.md"))
    assert readmes
    for readme in readmes:
        assert f"@v{__version__}" in readme.read_text(encoding="utf-8"), readme.name


def test_changelog_documents_the_current_release():
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert f"## [{__version__}]" in changelog
