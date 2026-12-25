# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [0.3.0] - 2026-12-25

### Added
- Browser-based settings UI (`ai-alerts ui`): sound studio with drag & drop
  audio upload and instant preview, popup designer (colors, size sliders,
  durations, button/hint texts) with live preview, behavior toggles, messages
  editor, hook status, snooze controls. Token-protected, bound to localhost
  only.
- Test suite (59 tests) covering config, engine, installer and web UI.
- GitHub Actions CI: lint + tests on macOS/Linux/Windows with Python 3.9/3.13,
  Swift popup compile check, wheel asset verification.
- This changelog.

### Fixed
- Windows notification backend crashing with `NameError` (dead code referencing
  an undefined variable).
- `ai-alerts` binary resolution inside hook commands when invoked via
  `python -m`.
- Filename sanitization producing ugly trailing/double underscores.

## [0.2.0] - 2026-12-25

### Added
- Custom sound files: `sounds` config accepts full file paths (mp3, wav, aiff,
  m4a on macOS/Linux; wav on Windows) and names of files in `~/Library/Sounds`.
- Popup customization: `popup_colors` per category (hex), `popup_size`
  width/height, `popup_button` / `popup_hint` texts. Native Swift popup layout
  is now fully dynamic.
- `messages` config for custom/localized alert texts.

### Fixed
- Dedupe state silently failing to persist in fresh data directories.

## [0.1.0] - 2026-12-25

### Added
- Initial release: sound, big always-on-top popup and system notifications for
  Devin, Claude Code and Codex permission/input requests and completions.
- Native macOS Swift popup visible across Spaces and full-screen apps.
- Linux (notify-send/zenity/paplay) and Windows (toast/winsound/tkinter)
  best-effort backends.
- Idempotent hook installer with backups for all three agents.
- CLI: install/uninstall/test/status/doctor/snooze/history/config.
