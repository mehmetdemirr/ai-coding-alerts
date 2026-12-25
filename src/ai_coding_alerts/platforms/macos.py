"""macOS alert backend: osascript notifications, afplay sounds, native Swift popup."""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

from .. import config as cfg
from .base import Platform, spawn_detached
from .tkpopup import tk_popup_command


def applescript_escape(text: str) -> str:
    return str(text).replace("\\", "\\\\").replace('"', '\\"')


def run_osascript(script: str, timeout: float = 2.5) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["osascript", "-e", script],
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


class MacOSPlatform(Platform):
    name = "macos"

    def notify(self, title: str, message: str, subtitle: str = "") -> bool:
        script = f'display notification "{applescript_escape(message)}" with title "{applescript_escape(title)}"'
        if subtitle:
            script += f' subtitle "{applescript_escape(subtitle)}"'
        try:
            result = run_osascript(script)
        except Exception:
            return False
        return result.returncode == 0

    def play_sound(self, category: str, sound_name: str = "") -> bool:
        if not sound_name:
            sound_name = {"attention": "Ping", "complete": "Glass"}.get(category, "Pop")
        sound_path = Path("/System/Library/Sounds") / f"{sound_name}.aiff"
        if not sound_path.exists():
            return False
        try:
            spawn_detached(["afplay", str(sound_path)])
            return True
        except Exception:
            return False

    def stop_popup(self) -> None:
        pid_path = cfg.popup_pid_path()
        try:
            pid = int(pid_path.read_text().strip())
        except Exception:
            return
        try:
            result = subprocess.run(
                ["ps", "-p", str(pid), "-o", "command="],
                capture_output=True,
                text=True,
                timeout=1,
                check=False,
            )
            marker = str(cfg.popup_binary_path())
            if marker in result.stdout or "tk_popup" in result.stdout:
                os.kill(pid, 15)
                time.sleep(0.1)
        except Exception:
            pass

    def popup(
        self,
        category: str,
        title: str,
        message: str,
        subtitle: str,
        duration: float,
        all_screens: bool,
    ) -> bool:
        binary = cfg.popup_binary_path()
        if binary.exists() and os.access(binary, os.X_OK):
            command = [
                str(binary),
                "--kind", category,
                "--title", title,
                "--message", message,
                "--subtitle", subtitle,
                "--duration", str(duration),
            ]
            if all_screens:
                command.append("--all-screens")
        else:
            command = tk_popup_command(category, title, message, subtitle, duration)
            if not command:
                return False
        try:
            self.stop_popup()
            process = spawn_detached(command)
            time.sleep(0.25)
            if process.poll() is not None:
                return False
            try:
                cfg.popup_pid_path().write_text(str(process.pid))
            except Exception:
                pass
            return True
        except Exception:
            return False

    def frontmost_app(self) -> str:
        try:
            result = run_osascript(
                'tell application "System Events" to get name of first application process whose frontmost is true'
            )
        except Exception:
            return ""
        if result.returncode != 0:
            return ""
        return result.stdout.strip()

    def activate_app(self, app_name: str) -> bool:
        if not app_name:
            return False
        script = f'tell application "{applescript_escape(app_name)}" to activate'
        try:
            result = run_osascript(script)
        except Exception:
            return False
        return result.returncode == 0

    def capabilities(self):
        caps = super().capabilities()
        caps["native_popup_binary"] = cfg.popup_binary_path().exists()
        caps["swiftc"] = bool(_which("swiftc"))
        return caps


def _which(name: str) -> str:
    from shutil import which

    return which(name) or ""
