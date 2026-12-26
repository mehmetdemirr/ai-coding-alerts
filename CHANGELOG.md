# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.7.0] - 2026-12-26

### Added
- Metadata-only Turkish viral meme sound pack: curated source links, suggested
  alert-category mapping and installation instructions in
  `docs/viral-sounds.md` plus machine-readable
  `src/ai_coding_alerts/assets/viral-sounds.json`. Audio clips are not vendored;
  users can list them with `ai-alerts sounds list` and download clips
  individually with `ai-alerts sounds install <sound-id>` or the settings UI.
  A short GIF/MP4 demo is included in `docs/viral-sounds-demo.gif` and
  `docs/viral-sounds-demo.mp4`.
- README workflow demo media: a scripted Devin → YouTube → completion-popup
  walkthrough in `docs/alert-workflow-demo.gif` and
  `docs/alert-workflow-demo.mp4`, including a locally generated chime.

### Security
- `install.sh` now installs the newest stable release tag by default instead
  of tracking mutable `main`; set `AI_ALERTS_REF` to override the ref.
- The settings UI now renders dynamic content with DOM APIs instead of
  interpolating it into `innerHTML`, removing the panel's HTML-injection
  surface for custom paths, sound names and message templates.

### Fixed
- Config loading no longer shares mutable nested default dictionaries, so one
  configuration write cannot mutate the defaults used by a fresh state.
- Devin `ask_user_question` prompts now trigger input-needed attention alerts
  through a matched `PreToolUse` hook.
- Linux and Windows popup cleanup now validate the stored process identity
  before terminating it, avoiding stale PID reuse killing unrelated processes.
- Config, state and agent hook files are written atomically, so an interrupted
  write cannot leave a truncated JSON file behind.
- Windows custom `.wav` paths containing quotes or other special characters
  are now embedded safely in the generated playback helper.
- The installer's Python version check now accepts future Python major
  versions instead of only Python 3.x.

### Development
- Ruff formatting is now enforced in `make check` and CI; `make format`
  applies the canonical formatting locally.
- Release metadata tests keep the package version, README install pins and
  changelog entry in sync.

## [0.6.0] - 2026-12-26

### Added
- `ai-alerts ui --port <port>` for optionally pinning the settings UI to a
  fixed localhost port. The default remains an OS-assigned random port, and
  every launch still uses a fresh security token.
- `Makefile` with `setup`, `check`, `release-check`, `build`, `verify-wheel`
  and `ui` targets for local development.

## [0.5.3] - 2026-12-25

### Fixed
- Language preference was stored in localStorage, but the panel serves from
  a random port each launch — a new origin wiped the preference and the UI
  reverted to English. Preference now lives in the server-side config
  (`ui_language`) and survives restarts.

## [0.5.2] - 2026-12-25

### Fixed
- Switch pills stretched across the whole row after the v0.5.1 label fix —
  the row's `flex: 1` label rule now excludes the switch.

## [0.5.1] - 2026-12-25

### Fixed
- **Panel toggle switches never worked** (since v0.3.0): the switch wrapper
  was a `span` instead of a `label`, so clicks never reached the checkbox.
  All nine toggles are now clickable.
- Snooze controls redesign: duration buttons only show when not snoozed;
  while snoozed the remaining time and an end-snooze button appear instead.
  The state can no longer display a confusing "0m".

## [0.5.0] - 2026-12-25

### Added
- Multilingual settings UI: English and Turkish, auto-detected from the
  browser language with a manual EN/TR switcher in the header. Preference
  persists across sessions.

## [0.4.1] - 2026-12-25

### Changed
- `suppress_when_frontmost` now defaults to **false**. With multi-project
  apps like Devin Desktop or multi-tab terminals the frontmost guess is wrong
  too often, and silently swallowing alerts defeats the purpose of the tool.

## [0.4.0] - 2026-12-25

### Added
- `popup_position` config (center/top/bottom) and a position picker in the
  settings UI — the popup can now hug the top or bottom edge.
- `sound_volume` config (0-1) with a volume slider in the settings UI.
  Uses `afplay -v` on macOS and `paplay --volume` on Linux. (Windows'
  winsound API has no volume control.)
- Platform adapter unit tests.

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
