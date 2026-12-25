"""Abstract platform interface for alerts."""

from __future__ import annotations

import subprocess
import sys
from typing import Any


class Platform:
    """Base platform adapter. All methods are best-effort and never raise."""

    name = "base"

    def notify(self, title: str, message: str, subtitle: str = "") -> bool:
        return False

    def play_sound(self, category: str, sound_name: str = "") -> bool:
        return False

    def popup(
        self,
        category: str,
        title: str,
        message: str,
        subtitle: str,
        duration: float,
        all_screens: bool,
    ) -> bool:
        return False

    def stop_popup(self) -> None:
        return None

    def frontmost_app(self) -> str:
        return ""

    def activate_app(self, app_name: str) -> bool:
        return False

    def capabilities(self) -> dict[str, Any]:
        return {
            "platform": self.name,
            "notify": type(self).notify is not Platform.notify,
            "sound": type(self).play_sound is not Platform.play_sound,
            "popup": type(self).popup is not Platform.popup,
        }


def spawn_detached(command: list[str], **popen_kwargs: Any) -> subprocess.Popen:
    """Start a fully detached child process that survives the hook process."""
    kwargs: dict[str, Any] = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
    }
    if sys.platform == "win32":
        kwargs["creationflags"] = (
            getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
            | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
            | getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        )
    else:
        kwargs["start_new_session"] = True
    kwargs.update(popen_kwargs)
    return subprocess.Popen(command, **kwargs)
