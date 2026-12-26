"""Windows alert backend: PowerShell toast notifications, winsound, tkinter popup.

Windows support is experimental: hook execution depends on how each agent
invokes shell commands on Windows. The alert channels themselves are
best-effort and degrade gracefully.
"""

from __future__ import annotations

import contextlib
import time

from .. import config as cfg
from .base import Platform, spawn_detached
from .tkpopup import tk_popup_command


def powershell(script: str, timeout: float = 5.0):
    import subprocess

    for binary in ("powershell.exe", "pwsh.exe", "powershell", "pwsh"):
        try:
            return subprocess.run(
                [binary, "-NoProfile", "-NonInteractive", "-Command", script],
                capture_output=True,
                timeout=timeout,
                check=False,
            )
        except FileNotFoundError:
            continue
        except Exception:
            return None
    return None


class WindowsPlatform(Platform):
    name = "windows"

    def notify(self, title: str, message: str, subtitle: str = "") -> bool:
        body = message if not subtitle else f"{subtitle} - {message}"
        def esc(text: str) -> str:
            return text.replace("`", "``").replace('"', '`"').replace("$", "`$")

        full = (
            "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications,\n"
            " ContentType = WindowsRuntime] | Out-Null\n"
            f'$Title = "{esc(title)}"\n'
            f'$Message = "{esc(body)}"\n'
            "$template = [Windows.UI.Notifications.ToastTemplateType]::ToastText02\n"
            "$xml = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent($template)\n"
            "$nodes = $xml.GetElementsByTagName('text')\n"
            "$nodes.Item(0).AppendChild($xml.CreateTextNode($Title)) | Out-Null\n"
            "$nodes.Item(1).AppendChild($xml.CreateTextNode($Message)) | Out-Null\n"
            "$toast = [Windows.UI.Notifications.ToastNotification]::new($xml)\n"
            "$notifier = [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('AI Coding Alerts')\n"
            "$notifier.Show($toast)\n"
        )
        result = powershell(full)
        return bool(result is not None and result.returncode == 0)

    def play_sound(self, category: str, sound_name: str = "", volume: float = 1.0) -> bool:
        # winsound has no volume control; the parameter is accepted and ignored.
        # winsound is stdlib on Windows; playing is blocking, so spawn it.
        if sound_name and ("/" in sound_name or "\\" in sound_name or "~" in sound_name):
            from pathlib import Path

            path = Path(sound_name).expanduser()
            if path.exists() and path.suffix.lower() == ".wav":
                escaped = str(path).replace("'", "\\'")
                code = f"import winsound;winsound.PlaySound(r'{escaped}',winsound.SND_FILENAME)"
            else:
                # winsound only plays wav; non-wav custom files unsupported on Windows
                code = ""
        else:
            alias = {
                "attention": "SystemExclamation",
                "complete": "SystemAsterisk",
                "info": "SystemDefault",
            }.get(category, "SystemDefault")
            code = (
                "import winsound,time;"
                f"winsound.PlaySound('{alias}',winsound.SND_ALIAS);"
            )
        if not code:
            return False
        try:
            import sys

            spawn_detached([sys.executable, "-c", code])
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
        command = tk_popup_command(category, title, message, subtitle, options)
        if command is None:
            return False
        try:
            self.stop_popup()
            process = spawn_detached(command)
            time.sleep(0.25)
            if process.poll() is not None:
                return False
            with contextlib.suppress(Exception):
                cfg.popup_pid_path().write_text(str(process.pid))
            return True
        except Exception:
            return False

    def _process_command(self, pid: int) -> str:
        script = (
            f'$p = Get-CimInstance Win32_Process -Filter "ProcessId={pid}" -ErrorAction SilentlyContinue; '
            "if ($p) { $p.CommandLine }"
        )
        result = powershell(script, timeout=2)
        if result is None or result.returncode != 0:
            return ""
        output = result.stdout
        if isinstance(output, bytes):
            return output.decode("utf-8", errors="replace")
        return str(output)

    def stop_popup(self) -> None:
        pid_path = cfg.popup_pid_path()
        try:
            pid = int(pid_path.read_text().strip())
        except Exception:
            return
        if "tk_popup" not in self._process_command(pid).lower():
            return
        try:
            import subprocess

            subprocess.run(
                ["taskkill", "/PID", str(pid), "/F"],
                capture_output=True,
                timeout=2,
                check=False,
            )
        except Exception:
            pass
        with contextlib.suppress(OSError):
            pid_path.unlink()

    def frontmost_app(self) -> str:
        # Reliable foreground-window detection requires Win32 interop;
        # skipped for now, so frontmost suppression stays inactive on Windows.
        return ""

    def activate_app(self, app_name: str) -> bool:
        return False
