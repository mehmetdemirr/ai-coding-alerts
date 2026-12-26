"""Local settings UI: `ai-alerts ui` serves a browser-based settings panel.

Security model: binds to 127.0.0.1 only, uses a random port by default, and
every request must carry a random per-session token in the path. The token is
only printed to the terminal / opened in the user's browser, so other local
processes and CSRF-driven websites cannot reach the API.
"""

from __future__ import annotations

import contextlib
import json
import secrets
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from . import __version__, engine, installer, viral_sounds
from . import config as cfg
from .platforms import get_platform

MAX_UPLOAD_BYTES = 15 * 1024 * 1024
AUDIO_EXTENSIONS = {".mp3", ".wav", ".aiff", ".aif", ".m4a", ".ogg", ".flac"}


def sounds_dir() -> Path:
    return viral_sounds.sounds_dir()


def sanitize_filename(name: str) -> str:
    return viral_sounds.sanitize_filename(name)


def list_system_sounds() -> list[str]:
    names: list[str] = []
    if sys.platform == "darwin":
        for base in (Path("/System/Library/Sounds"), Path.home() / "Library" / "Sounds"):
            if base.exists():
                for item in sorted(base.iterdir()):
                    if item.suffix.lower() in AUDIO_EXTENSIONS:
                        names.append(item.stem)
    return sorted(set(names))


def list_user_sounds() -> list[dict[str, str]]:
    result = []
    folder = sounds_dir()
    for item in sorted(folder.iterdir()):
        if item.suffix.lower() in AUDIO_EXTENSIONS and item.is_file():
            result.append({"name": item.stem, "path": str(item)})
    return result


def merged_messages() -> dict[str, str]:
    return dict(cfg.DEFAULT_MESSAGES)


class UIState:
    def __init__(self) -> None:
        self.token = secrets.token_urlsafe(18)


def make_handler(state: UIState):
    html_path = Path(__file__).resolve().parent / "assets" / "webui.html"

    class Handler(BaseHTTPRequestHandler):
        server_version = "ai-coding-alerts-ui"

        def log_message(self, *args: Any) -> None:  # keep the terminal quiet
            pass

        # ---------- helpers ----------
        def _parts(self) -> tuple[str, str, dict[str, list[str]]]:
            parsed = urlparse(self.path)
            parts = [unquote(p) for p in parsed.path.strip("/").split("/") if p]
            token = parts[0] if parts else ""
            rest = "/" + "/".join(parts[1:]) if len(parts) > 1 else "/"
            return token, rest, parse_qs(parsed.query)

        def _authorized(self) -> bool:
            token, _, _ = self._parts()
            return secrets.compare_digest(token, state.token)

        def _send_json(self, data: Any, status: int = 200) -> None:
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _send_html(self, html: bytes) -> None:
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(html)

        def _read_body(self) -> bytes:
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = 0
            if length <= 0 or length > MAX_UPLOAD_BYTES:
                return b""
            return self.rfile.read(length)

        # ---------- routing ----------
        def do_GET(self) -> None:
            if not self._authorized():
                self._send_json({"ok": False, "error": "forbidden"}, 403)
                return
            _, rest, _query = self._parts()
            if rest == "/":
                try:
                    self._send_html(html_path.read_bytes())
                except Exception:
                    self._send_json({"ok": False, "error": "ui asset missing"}, 500)
                return
            if rest == "/api/state":
                config = cfg.load_config()
                hooks = {tool: installer.hooks_status(tool) for tool in installer.TOOL_SPECS}
                self._send_json(
                    {
                        "ok": True,
                        "version": __version__,
                        "platform": sys.platform,
                        "config": config,
                        "config_path": str(cfg.config_path()),
                        "default_messages": merged_messages(),
                        "sounds": {
                            "system": list_system_sounds(),
                            "user": list_user_sounds(),
                        },
                        "viral_sounds": viral_sounds.sound_statuses(),
                        "hooks": {
                            tool: {"installed": info["installed"], "events": info["events"]}
                            for tool, info in hooks.items()
                        },
                    }
                )
                return
            if rest == "/api/snooze-state":
                self._send_json({"ok": True, "remaining": engine.snooze_remaining()})
                return
            self._send_json({"ok": False, "error": "not found"}, 404)

        def do_POST(self) -> None:
            if not self._authorized():
                self._send_json({"ok": False, "error": "forbidden"}, 403)
                return
            _, rest, query = self._parts()

            if rest == "/api/config":
                try:
                    partial = json.loads(self._read_body() or b"{}")
                except Exception:
                    self._send_json({"ok": False, "error": "invalid json"}, 400)
                    return
                if not isinstance(partial, dict):
                    self._send_json({"ok": False, "error": "invalid payload"}, 400)
                    return
                allowed = set(cfg.DEFAULT_CONFIG) | {"messages"}
                safe = {key: value for key, value in partial.items() if key in allowed}
                raw = cfg.load_raw_config()
                merged = cfg.deep_merge(raw, safe)
                cfg.save_config(merged)
                self._send_json({"ok": True})
                return

            if rest in ("/api/test/permission", "/api/test/complete"):
                category = "attention" if "permission" in rest else "complete"
                payload = {
                    "hook_event_name": "PermissionRequest" if category == "attention" else "Stop",
                    "tool_name": "Bash" if category == "attention" else "",
                    "cwd": str(Path.home()),
                    "session_id": f"ui-test-{secrets.token_hex(3)}",
                }

                def fire() -> None:
                    engine.emit_alert("test", payload["hook_event_name"], payload, force=True)

                threading.Thread(target=fire, daemon=True).start()
                self._send_json({"ok": True})
                return

            if rest == "/api/snooze":
                try:
                    data = json.loads(self._read_body() or b"{}")
                    minutes = float(data.get("minutes", 15))
                except Exception:
                    minutes = 15.0
                import time

                cfg.data_dir().mkdir(parents=True, exist_ok=True)
                cfg.snooze_path().write_text(str(time.time() + max(0.0, minutes) * 60))
                self._send_json({"ok": True})
                return

            if rest == "/api/unsnooze":
                with contextlib.suppress(FileNotFoundError):
                    cfg.snooze_path().unlink()
                self._send_json({"ok": True})
                return

            if rest == "/api/sound/upload":
                raw_name = (query.get("name") or ["sound"])[0]
                name = sanitize_filename(raw_name)
                ext = Path(name).suffix.lower()
                if ext not in AUDIO_EXTENSIONS:
                    self._send_json({"ok": False, "error": f"unsupported file type {ext or '(none)'}"}, 400)
                    return
                body = self._read_body()
                if not body:
                    self._send_json({"ok": False, "error": "empty or too large"}, 400)
                    return
                target = sounds_dir() / name
                target.write_bytes(body)
                with contextlib.suppress(OSError):
                    target.chmod(0o600)
                self._send_json({"ok": True, "name": name, "path": str(target)})
                return

            if rest == "/api/sound/install-viral":
                try:
                    data = json.loads(self._read_body() or b"{}")
                except Exception:
                    data = {}
                sound_id = str(data.get("id") or "")
                if not sound_id:
                    self._send_json({"ok": False, "error": "missing sound id"}, 400)
                    return
                try:
                    result = viral_sounds.download_sound(sound_id)
                except ValueError:
                    self._send_json({"ok": False, "error": "unknown viral sound"}, 404)
                    return
                except viral_sounds.ViralSoundDownloadError as exc:
                    self._send_json({"ok": False, "error": str(exc)}, 502)
                    return
                self._send_json(result)
                return

            if rest == "/api/sound/preview":
                try:
                    data = json.loads(self._read_body() or b"{}")
                except Exception:
                    data = {}
                sound = str(data.get("sound") or "")
                category = str(data.get("category") or "info")
                platform = get_platform()
                ok = platform.play_sound(category, sound) if sound else platform.play_sound(category, "")
                self._send_json({"ok": bool(ok)})
                return

            if rest == "/api/sound/delete":
                raw_name = (query.get("name") or [""])[0]
                target = sounds_dir() / sanitize_filename(raw_name)
                try:
                    target.unlink()
                    self._send_json({"ok": True})
                except FileNotFoundError:
                    self._send_json({"ok": False, "error": "not found"}, 404)
                return

            self._send_json({"ok": False, "error": "not found"}, 404)

    return Handler


def serve(open_browser: bool = True, port: int | None = None) -> int:
    state = UIState()
    bind_port = 0 if port is None else port
    try:
        server = ThreadingHTTPServer(("127.0.0.1", bind_port), make_handler(state))
    except OSError as exc:
        if port is None:
            print(f"Could not start settings UI on a random local port: {exc}", file=sys.stderr)
        else:
            print(f"Could not start settings UI on 127.0.0.1:{port}: {exc}", file=sys.stderr)
        return 1
    port = server.server_address[1]
    url = f"http://127.0.0.1:{port}/{state.token}/"
    print(f"AI Coding Alerts settings UI: {url}", flush=True)
    print("Press Ctrl+C to stop.", flush=True)
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
    return 0
