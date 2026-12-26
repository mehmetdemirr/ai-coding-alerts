"""Linux alert backend: notify-send, paplay/aplay, zenity/yad or tkinter popup.

Best-effort: desktop Linux environments vary a lot. Anything missing simply
falls back to the next channel; `ai-alerts doctor` reports what was found.
"""

from __future__ import annotations

import contextlib
import shutil
import subprocess
import time
from pathlib import Path

from .. import config as cfg
from .base import Platform, spawn_detached
from .tkpopup import tk_popup_command

SOUND_FILES = {
    "attention": "/usr/share/sounds/freedesktop/stereo/dialog-warning.oga",
    "complete": "/usr/share/sounds/freedesktop/stereo/complete.oga",
    "info": "/usr/share/sounds/freedesktop/stereo/message.oga",
}


class LinuxPlatform(Platform):
    name = "linux"

    def notify(self, title: str, message: str, subtitle: str = "") -> bool:
        binary = shutil.which("notify-send")
        if not binary:
            return False
        body = message if not subtitle else f"{subtitle} — {message}"
        try:
            spawn_detached(
                [
                    binary,
                    "--app-name=AI Coding Alerts",
                    "--urgency=critical",
                    title,
                    body,
                ]
            )
            return True
        except Exception:
            return False

    def play_sound(self, category: str, sound_name: str = "", volume: float = 1.0) -> bool:
        custom = resolve_custom_sound(sound_name)
        path = custom or Path(SOUND_FILES.get(category, SOUND_FILES["info"]))
        return self._play_file(path, volume) or self._bell()

    def _play_file(self, path: Path, volume: float = 1.0) -> bool:
        if not path.exists():
            return False
        for player in ("paplay", "aplay", "pw-play"):
            binary = shutil.which(player)
            if not binary:
                continue
            command = [binary]
            if player == "paplay":
                try:
                    level = max(0.0, min(1.0, float(volume)))
                except (TypeError, ValueError):
                    level = 1.0
                if level < 1.0:
                    command.append(f"--volume={int(level * 65536)}")
            command.append(str(path))
            try:
                spawn_detached(command)
                return True
            except Exception:
                continue
        return False

    def _bell(self) -> bool:
        try:
            spawn_detached(["sh", "-c", "printf '\\a'"])
            return True
        except Exception:
            return False

    def popup(
        self,
        category: str,
        title: str,
        message: str,
        subtitle: str,
        options: dict,
    ) -> bool:
        duration = float(options.get("duration", 8) or 0)
        command = self._zenity_command(
            category, title, message, subtitle, duration, width=int(options.get("width", 640) or 640)
        )
        if command is None:
            command = tk_popup_command(category, title, message, subtitle, options)
        if command is None:
            return False
        try:
            self._stop_existing_popup()
            process = spawn_detached(command)
            time.sleep(0.25)
            if process.poll() is not None:
                return False
            with contextlib.suppress(Exception):
                cfg.popup_pid_path().write_text(str(process.pid))
            return True
        except Exception:
            return False

    def _zenity_command(self, category, title, message, subtitle, duration, width=640):
        binary = shutil.which("zenity")
        if not binary:
            return None
        body = message if not subtitle else f"{subtitle} — {message}"
        kind = "warning" if category == "attention" else "info"
        command = [
            binary,
            f"--{kind}",
            "--title",
            title,
            "--text",
            f"{title}\n\n{body}",
            "--width",
            str(int(width or 640)),
        ]
        if duration and duration > 0:
            # zenity has no auto-close; wrap with timeout.
            return ["timeout", str(max(1, int(duration))), *command]
        return command

    def stop_popup(self) -> None:
        self._stop_existing_popup()

    def _process_argv(self, pid: int) -> list[str]:
        try:
            raw = Path(f"/proc/{pid}/cmdline").read_bytes()
        except OSError:
            return []
        return [part.decode("utf-8", errors="replace") for part in raw.split(b"\0") if part]

    def _is_popup_process(self, argv: list[str]) -> bool:
        if not argv:
            return False
        executable = Path(argv[0]).name.lower()
        if executable == "zenity":
            return True
        if executable == "timeout":
            return any(Path(arg).name == "zenity" for arg in argv[1:])
        if executable.startswith("python"):
            return any("tk_popup" in arg for arg in argv[1:])
        return False

    def _stop_existing_popup(self) -> None:
        pid_path = cfg.popup_pid_path()
        try:
            pid = int(pid_path.read_text().strip())
        except Exception:
            return
        if not self._is_popup_process(self._process_argv(pid)):
            return
        try:
            import os
            import signal

            os.kill(pid, signal.SIGTERM)
            time.sleep(0.1)
        except Exception:
            pass
        with contextlib.suppress(OSError):
            pid_path.unlink()

    def frontmost_app(self) -> str:
        xdotool = shutil.which("xdotool")
        if not xdotool:
            return ""
        try:
            result = subprocess.run(
                [xdotool, "getactivewindow", "getwindowname"],
                capture_output=True,
                text=True,
                timeout=1,
                check=False,
            )
        except Exception:
            return ""
        if result.returncode != 0:
            return ""
        return result.stdout.strip()

    def activate_app(self, app_name: str) -> bool:
        wmctrl = shutil.which("wmctrl")
        if not wmctrl or not app_name:
            return False
        try:
            result = subprocess.run(
                [wmctrl, "-a", app_name],
                capture_output=True,
                timeout=2,
                check=False,
            )
            return result.returncode == 0
        except Exception:
            return False

    def capabilities(self):
        caps = super().capabilities()
        for tool in ("notify-send", "zenity", "paplay", "xdotool", "wmctrl"):
            caps[tool] = bool(shutil.which(tool))
        return caps


def resolve_custom_sound(sound_name: str):
    """Return a Path when the sound setting is an explicit file path."""
    if not sound_name:
        return None
    if "/" not in sound_name and "\\" not in sound_name and "~" not in sound_name:
        return None
    path = Path(sound_name).expanduser()
    return path if path.exists() else None
