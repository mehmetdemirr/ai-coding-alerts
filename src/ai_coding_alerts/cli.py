"""ai-alerts command line interface."""

from __future__ import annotations

import argparse
import contextlib
import json
import sys
import time
from pathlib import Path

from . import __version__, engine, installer, viral_sounds, webui
from . import config as cfg
from .platforms import get_platform


def cmd_hook(args: argparse.Namespace) -> int:
    raw = sys.stdin.read()
    return engine.handle_hook(args.tool, args.event, raw)


def cmd_install(args: argparse.Namespace) -> int:
    tools = args.tools or None
    results = installer.install(tools)
    print(f"ai-coding-alerts {__version__} — installing hooks\n")
    for result in results:
        if result.get("tool") == "popup":
            if result.get("compiled"):
                print("  popup     native macOS popup compiled")
            else:
                reason = result.get("reason", "")
                if reason == "not-macos":
                    continue
                print(f"  popup     native popup skipped ({reason}), tkinter fallback will be used")
            continue
        print(
            f"  {result['tool']:<10} hooks: {result['added']} added, "
            f"{result['removed']} replaced → {result['config']}"
        )
    print("\nDone. Start a NEW agent session for hooks to load.")
    print("Test with: ai-alerts test permission")
    return 0


def cmd_uninstall(args: argparse.Namespace) -> int:
    results = installer.uninstall(args.tools or None)
    for result in results:
        print(f"  {result['tool']:<10} removed {result['removed']} hook(s)")
    print("Hooks removed. Config and logs kept in", cfg.data_dir())
    return 0


def cmd_test(args: argparse.Namespace) -> int:
    kind = args.kind or "permission"
    category = "attention" if kind in {"attention", "permission", "input"} else "complete"
    payload = {
        "hook_event_name": "PermissionRequest" if category == "attention" else "Stop",
        "tool_name": "Bash" if category == "attention" else "",
        "cwd": str(Path.home()),
        "session_id": "manual-test",
    }
    return engine.emit_alert("test", payload["hook_event_name"], payload, force=True)


def cmd_snooze(args: argparse.Namespace) -> int:
    minutes = args.minutes if args.minutes is not None else 15.0
    until = time.time() + max(0.0, minutes) * 60
    cfg.data_dir().mkdir(parents=True, exist_ok=True)
    cfg.snooze_path().write_text(str(until))
    print(f"Snoozed for {minutes:g} minutes.")
    return 0


def cmd_unsnooze(_args: argparse.Namespace) -> int:
    with contextlib.suppress(FileNotFoundError):
        cfg.snooze_path().unlink()
    print("Snooze cleared.")
    return 0


def cmd_status(_args: argparse.Namespace) -> int:
    config = cfg.load_config()
    platform = get_platform()
    remaining = engine.snooze_remaining()
    print(f"Version: {__version__}")
    print(f"Platform: {platform.name}")
    print(f"Data dir: {cfg.data_dir()}")
    print(f"Enabled: {config.get('enabled')}")
    print(f"Sound: {config.get('sound')}")
    print(f"Notifications: {config.get('notifications')}")
    print(f"Popup: {config.get('popup')}  durations: {config.get('popup_durations')}")
    print(f"Focus attention: {config.get('focus_attention')}  focus complete: {config.get('focus_complete')}")
    print(f"Suppress when frontmost: {config.get('suppress_when_frontmost')}")
    print(f"Snooze: {int(remaining // 60)}m {int(remaining % 60)}s" if remaining else "Snooze: off")
    print("Hooks:")
    for tool in installer.TOOL_SPECS:
        status = installer.hooks_status(tool)
        if status["installed"]:
            marker = "installed"
        elif not status["config_exists"]:
            marker = "no config"
        else:
            marker = "not installed"
        events = f" ({', '.join(status['events'])})" if status["events"] else ""
        print(f"  {tool:<8} {marker}{events}")
    return 0


def cmd_doctor(_args: argparse.Namespace) -> int:
    platform = get_platform()
    print(f"ai-coding-alerts {__version__}")
    print(f"python: {sys.version.split()[0]} ({sys.executable})")
    print(f"platform: {sys.platform}")
    caps = platform.capabilities()
    print("capabilities:")
    for key, value in sorted(caps.items()):
        if isinstance(value, bool):
            print(f"  {'ok ' if value else 'no '} {key}")
        else:
            print(f"      {key}: {value}")
    print("hooks:")
    for tool in installer.TOOL_SPECS:
        status = installer.hooks_status(tool)
        print(f"  {tool}: {'installed' if status['installed'] else 'not installed'}")
    print(f"binary command used in hooks: {installer.alerts_binary_command()}")
    try:
        import tkinter  # noqa: F401

        print("tkinter fallback popup: available")
    except Exception:
        print("tkinter fallback popup: NOT available")
    return 0


def cmd_history(args: argparse.Namespace) -> int:
    count = max(1, args.count or 10)
    path = cfg.log_path()
    if not path.exists():
        print("No alerts logged yet.")
        return 0
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()[-count:]
    for line in lines:
        try:
            item = json.loads(line)
            print(
                f"{item.get('ts', '-')}  {item.get('tool', '-'):7}  "
                f"{item.get('category', '-'):9}  {item.get('status', '-'):8}  "
                f"{item.get('title', '-')}"
            )
        except Exception:
            print(line)
    return 0


def cmd_config(args: argparse.Namespace) -> int:
    if not args.key:
        print(f"Config file: {cfg.config_path()}")
        if cfg.config_path().exists():
            print(cfg.config_path().read_text(encoding="utf-8"))
        else:
            print("(does not exist yet — defaults in use)")
        return 0
    if args.value is None:
        data = cfg.load_config()
        node = data
        for part in args.key.split("."):
            if not isinstance(node, dict) or part not in node:
                print("(unset)")
                return 1
            node = node[part]
        print(json.dumps(node, ensure_ascii=False))
        return 0
    cfg.set_config_value(args.key, args.value)
    print(f"Set {args.key} = {args.value}")
    return 0


def cmd_sounds_list(_args: argparse.Namespace) -> int:
    statuses = viral_sounds.sound_statuses()
    print("Turkish viral meme sounds — download only the clips you want\n")
    current_category = ""
    for sound in statuses:
        if sound["category"] != current_category:
            current_category = sound["category"]
            print(f"{current_category}:")
        downloaded = "[downloaded]" if sound["downloaded"] else ""
        print(f"  {sound['id']:<52} {sound['duration_seconds']:>4.1f}s  {downloaded:<12} {sound['title']}")
    print("\nDownload one:")
    print("  ai-alerts sounds install cevap-versene")
    print("Download and activate it for its recommended category:")
    print("  ai-alerts sounds install cevap-versene --use")
    return 0


def cmd_sounds_install(args: argparse.Namespace) -> int:
    try:
        result = viral_sounds.download_sound(args.sound_id, overwrite=args.force)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        print("Run 'ai-alerts sounds list' to see valid sound ids.", file=sys.stderr)
        return 2
    except viral_sounds.ViralSoundDownloadError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    action = "Already downloaded" if result["already_exists"] else "Downloaded"
    print(f"{action}: {result['title']}")
    print(f"File: {result['path']}")
    if sys.platform == "win32" and not result["filename"].lower().endswith(".wav"):
        print("Warning: Windows playback requires a .wav file; convert this clip before using it.")

    category = args.category or result["category"]
    if args.use or args.category:
        cfg.set_config_value(f"sounds.{category}", result["path"])
        print(f"Set sounds.{category} = {result['path']}")
    else:
        print(f"Activate with: ai-alerts config sounds.{category} {json.dumps(result['path'])}")
    return 0


def ui_port(value: str) -> int:
    try:
        port = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("port must be a number") from exc
    if not 1 <= port <= 65535:
        raise argparse.ArgumentTypeError("port must be between 1 and 65535")
    return port


def cmd_ui(args: argparse.Namespace) -> int:
    return webui.serve(open_browser=not args.no_browser, port=args.port)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ai-alerts",
        description="Sound, popup and notification alerts for AI coding agents (Devin, Claude Code, Codex).",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command")

    p_hook = sub.add_parser("hook", help="hook entrypoint (reads JSON payload from stdin)")
    p_hook.add_argument("tool", choices=["devin", "claude", "codex"])
    p_hook.add_argument("event", nargs="?", default="")
    p_hook.set_defaults(func=cmd_hook)

    p_install = sub.add_parser("install", help="install hooks into detected agent configs")
    p_install.add_argument("--tools", nargs="+", choices=list(installer.TOOL_SPECS), default=None)
    p_install.set_defaults(func=cmd_install)

    p_uninstall = sub.add_parser("uninstall", help="remove hooks from agent configs")
    p_uninstall.add_argument("--tools", nargs="+", choices=list(installer.TOOL_SPECS), default=None)
    p_uninstall.set_defaults(func=cmd_uninstall)

    p_test = sub.add_parser("test", help="fire a test alert")
    p_test.add_argument(
        "kind", nargs="?", default="permission", choices=["permission", "complete", "attention", "input"]
    )
    p_test.set_defaults(func=cmd_test)

    p_snooze = sub.add_parser("snooze", help="mute alerts for N minutes")
    p_snooze.add_argument("minutes", nargs="?", type=float, default=15.0)
    p_snooze.set_defaults(func=cmd_snooze)

    p_unsnooze = sub.add_parser("unsnooze", help="clear snooze")
    p_unsnooze.set_defaults(func=cmd_unsnooze)

    p_status = sub.add_parser("status", help="show configuration and hook status")
    p_status.set_defaults(func=cmd_status)

    p_doctor = sub.add_parser("doctor", help="diagnose platform capabilities")
    p_doctor.set_defaults(func=cmd_doctor)

    p_history = sub.add_parser("history", help="show recent alerts")
    p_history.add_argument("count", nargs="?", type=int, default=10)
    p_history.set_defaults(func=cmd_history)

    p_config = sub.add_parser("config", help="show or set configuration values")
    p_config.add_argument("key", nargs="?", default=None)
    p_config.add_argument("value", nargs="?", default=None)
    p_config.set_defaults(func=cmd_config)

    p_sounds = sub.add_parser("sounds", help="list and selectively download curated viral sounds")
    p_sounds.set_defaults(func=cmd_sounds_list)
    sounds_sub = p_sounds.add_subparsers(dest="sounds_command")

    p_sounds_list = sounds_sub.add_parser("list", help="list curated viral sounds")
    p_sounds_list.set_defaults(func=cmd_sounds_list)

    p_sounds_install = sounds_sub.add_parser("install", help="download one curated viral sound")
    p_sounds_install.add_argument("sound_id", help="sound id from 'ai-alerts sounds list'")
    p_sounds_install.add_argument("--force", action="store_true", help="replace an already downloaded file")
    p_sounds_install.add_argument(
        "--use",
        action="store_true",
        help="assign the downloaded file to its recommended alert category",
    )
    p_sounds_install.add_argument(
        "--category",
        choices=["attention", "complete", "info"],
        default=None,
        help="override the recommended category and assign the downloaded file to it",
    )
    p_sounds_install.set_defaults(func=cmd_sounds_install)

    p_ui = sub.add_parser("ui", help="open the browser-based settings panel")
    p_ui.add_argument("--no-browser", action="store_true", help="do not open the browser automatically")
    p_ui.add_argument(
        "--port",
        type=ui_port,
        default=None,
        help="use a fixed localhost port (default: choose a random free port)",
    )
    p_ui.set_defaults(func=cmd_ui)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    func = getattr(args, "func", None)
    if func is None:
        parser.print_help()
        return 0
    return int(func(args) or 0)


if __name__ == "__main__":
    sys.exit(main())
