"""Shared helper to launch the bundled tkinter fallback popup."""

from __future__ import annotations

import sys
from pathlib import Path


def tk_popup_script() -> Path:
    return Path(__file__).resolve().parent.parent / "assets" / "tk_popup.py"


def tk_popup_available() -> bool:
    if not tk_popup_script().exists():
        return False
    try:
        import tkinter  # noqa: F401

        return True
    except Exception:
        return False


def tk_popup_command(
    category: str,
    title: str,
    message: str,
    subtitle: str,
    options: dict,
) -> list[str] | None:
    """Command list for the fallback popup, or None when tkinter is unavailable."""
    script = tk_popup_script()
    if not script.exists():
        return None
    command = [
        sys.executable,
        str(script),
        "--kind",
        category,
        "--title",
        title,
        "--message",
        message,
        "--subtitle",
        subtitle,
        "--duration",
        str(options.get("duration", 8)),
        "--width",
        str(int(options.get("width", 620) or 620)),
        "--height",
        str(int(options.get("height", 220) or 220)),
    ]
    if options.get("accent"):
        command += ["--accent", str(options["accent"])]
    if options.get("button"):
        command += ["--button", str(options["button"])]
    if options.get("hint"):
        command += ["--hint", str(options["hint"])]
    if options.get("position") and options["position"] != "center":
        command += ["--position", str(options["position"])]
    return command
