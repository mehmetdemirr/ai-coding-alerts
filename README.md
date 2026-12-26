# AI Coding Alerts

<p align="right">
  <strong>English</strong> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.tr.md">Türkçe</a>
</p>

[![CI](https://github.com/mehmetdemirr/ai-coding-alerts/actions/workflows/ci.yml/badge.svg)](https://github.com/mehmetdemirr/ai-coding-alerts/actions/workflows/ci.yml)

Never miss your AI coding agent again. **ai-coding-alerts** fires a sound, a
large always-on-top popup and a system notification whenever your agent
**needs permission/input** or **finishes a response** — even when you are on
another desktop Space, in a full-screen app, or in a completely different
window.

Works with **[Devin](https://devin.ai)**, **[Claude Code](https://claude.com/claude-code)**
and **[Codex CLI](https://github.com/openai/codex)** — all three at once, from
a single shared engine. IDE-independent: everything happens at the OS level
through the agents' native lifecycle hooks.

![AI Coding Alerts workflow demo](docs/alert-workflow-demo.gif)

[Watch the MP4 with sound](docs/alert-workflow-demo.mp4)

## Why

AI coding agents regularly pause for minutes while you alt-tab away — then
sit idle waiting for a permission answer you never noticed. This tool makes
that impossible to miss:

| Event | Sound | Large popup | Notification |
|---|---|---|---|
| Agent needs permission / input | attention sound | sticky — stays until dismissed | yes |
| Agent finishes (Stop) | completion sound | auto-closes after 6 s | yes |

- **Cross-Space & full-screen aware on macOS** — native Swift popup at
  screen-saver window level with `canJoinAllSpaces`, shown on the display
  your mouse is on (or every display with `popup_all_screens`).
- **Never spammy** — skipped when you are already looking at the agent,
  deduplicated, snoozable.
- **Never blocks the agent** — hooks detach instantly and fire in the
  background.
- **Privacy first** — alert contents never include your code, commands or
  assistant text (`include_details` is off by default), anything logged is
  secret-redacted, and all data stays in a local directory with `0700`
  permissions.

## Install

### curl (macOS / Linux)

```sh
curl -fsSL https://raw.githubusercontent.com/mehmetdemirr/ai-coding-alerts/main/install.sh | sh
```

The installer prefers [pipx](https://pipx.pypa.io) and otherwise uses a
private venv in `~/.local/share/ai-coding-alerts` — it never touches your
system Python. After installing the CLI it runs `ai-alerts install`, which
registers hooks in every detected agent config.

By default it resolves and installs the newest stable release tag instead of
the mutable `main` branch. Set `AI_ALERTS_REF=main` in the environment if you
intentionally want the bleeding edge.

If `ai-alerts` is not found afterwards, add the bin directory to your PATH —
hooks already use absolute paths, this is only for interactive use:

```sh
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc && source ~/.zshrc
```

### pipx / pip (any platform, incl. Windows)

```sh
pipx install "git+https://github.com/mehmetdemirr/ai-coding-alerts.git@v0.7.0"
ai-alerts install
```

Use a release tag for reproducible installs. Omit `@v0.7.0` only when you
intentionally want the mutable `main` branch.

Requires Python 3.10+. Zero runtime dependencies — stdlib only.

### What the installer does

`ai-alerts install` is **idempotent and non-destructive**:

- Detects Devin (`~/.config/devin/config.json`), Claude Code
  (`~/.claude/settings.json`) and Codex (`~/.codex/hooks.json`) — or use
  `ai-alerts install --tools claude` to choose.
- Merges hook entries into your existing config; every other key is preserved.
- Replaces only hooks previously installed by this tool.
- Writes a timestamped backup of every config it touches into
  `~/.config/ai-coding-alerts/backups/`.
- On macOS, compiles the native Swift popup helper when `swiftc` (Xcode
  Command Line Tools) is available; otherwise falls back to a tkinter popup.

Then: **start a new agent session** — hooks are loaded when the agent starts.
On Codex, approve the hooks once via its `/hooks` review flow.

## Usage

```sh
ai-alerts ui                  # open the browser-based settings panel
ai-alerts ui --port 8765      # use a fixed local port instead of a random one
ai-alerts test permission     # fire a test permission alert
ai-alerts test complete       # fire a test completion alert
ai-alerts status              # config + hook installation status
ai-alerts doctor              # diagnose platform capabilities
ai-alerts snooze 15           # mute everything for 15 minutes
ai-alerts unsnooze
ai-alerts history 20          # recent alert log
ai-alerts sounds list         # list curated viral sounds
ai-alerts sounds install cevap-versene --use   # download one and activate it
ai-alerts config              # print config file
ai-alerts config popup false  # disable the big popup
ai-alerts config popup_colors.attention '"#bf3989"'   # custom accent color
ai-alerts config sounds.attention "~/Music/siren.mp3" # custom sound file
```

## Settings UI

`ai-alerts ui` opens a local settings panel in your browser — no cloud, no
telemetry, just a token-protected server on `127.0.0.1` that lives as long as
the command runs. The port is random by default; pass `--port` if you prefer
a fixed one (a fresh security token is still generated every launch):

- **Sound studio** — pick system sounds per category, upload your own audio
  files (drag & drop), preview them instantly
- **Popup designer** — accent colors, width/height sliders, durations,
  button/hint texts, with one-click live previews
- **Behavior toggles** — focus stealing, frontmost suppression, dedupe,
  privacy switches
- **Messages editor** — customize or localize every alert text
- **Hook status** — see which agents are wired up

Everything saves instantly to the same `config.json` the CLI uses.

## Configuration

Config lives in `~/.config/ai-coding-alerts/config.json`
(`%APPDATA%\ai-coding-alerts` on Windows). Defaults:

```json
{
  "sound": true,
  "notifications": true,
  "popup": true,
  "popup_all_screens": false,
  "popup_replaces_notification": false,
  "popup_durations": { "attention": 0, "complete": 6, "info": 8 },
  "popup_colors": { "attention": "", "complete": "", "info": "" },
  "popup_size": { "width": 640, "height": 230 },
  "suppress_when_frontmost": false,
  "focus_attention": true,
  "focus_complete": false,
  "dedupe_seconds": 2,
  "include_details": false
}
```

Highlights:

- `popup_durations.attention: 0` — permission popups stay until you dismiss
  them. Any positive number is seconds.
- `popup_all_screens` — mirror the popup onto every connected display.
- `focus_attention` — activate the agent's app when it needs input. If the
  space-switch annoys you, turn it off: the popup already comes to you.
- `suppress_when_frontmost` — off by default: a missed alert costs more than
  an extra one, and with multi-tab terminals or multi-project apps the
  frontmost guess is often wrong. Enable it if you prefer fewer popups while
  watching the agent.
- `include_details` — when `true`, alert messages include redacted command /
  response snippets. Off by default for privacy.
- `messages` — override any title/message template for localization, e.g.
  `{ "messages": { "complete_title": "{label} bitirdi" } }`.
- `popup_colors` — custom accent color per category as hex, e.g.
  `{ "popup_colors": { "attention": "#bf3989" } }`.
- `popup_size` — popup dimensions; go big: `{ "popup_size": { "width": 800,
  "height": 300 } }`.
- `popup_button` / `popup_hint` — custom button and hint texts.
- `popup_position` — `center` (default), `top` or `bottom` of the screen.
- `sound_volume` — playback volume 0.0-1.0 (macOS/Linux; not supported by
  the Windows sound API).
- `sounds` — per-category sounds. Use macOS sound names (`Ping`, `Glass`,
  `Pop`, `Hero`…), names of files you dropped into `~/Library/Sounds`, or
  **full paths to your own audio files** — mp3, wav, aiff and m4a all work on
  macOS, e.g. `{ "sounds": { "attention": "~/Music/siren.mp3" } }`. On Linux
  file paths play via `paplay`/`aplay`; on Windows only `.wav` files are
  supported (a winsound limitation).

For a metadata-only starter list of short Turkish viral meme sounds, see
[docs/viral-sounds.md](docs/viral-sounds.md) and the packaged JSON metadata in
[`src/ai_coding_alerts/assets/viral-sounds.json`](src/ai_coding_alerts/assets/viral-sounds.json).
The clips themselves are intentionally not vendored. Browse them with
`ai-alerts sounds list`, download one selectively with
`ai-alerts sounds install <sound-id>`, or use the per-clip download buttons in
`ai-alerts ui`.

![Selective Turkish viral sound download demo](docs/viral-sounds-demo.gif)

[MP4](docs/viral-sounds-demo.mp4)

## Platform support

| Channel | macOS | Linux | Windows |
|---|---|---|---|
| Sound | `afplay` system sounds | `paplay`/`aplay` freedesktop sounds, bell fallback | `winsound` system aliases |
| Notification | native via osascript | `notify-send` (critical urgency) | WinRT toast via PowerShell |
| Big popup | native Swift/AppKit (Spaces-aware) | `zenity` or tkinter fallback | tkinter |
| Frontmost-app suppression | yes | X11 via `xdotool` (best effort) | not yet |

Linux and Windows are best-effort community-supported targets; macOS is the
primary battle-tested platform. `ai-alerts doctor` shows exactly which
channels are available on your machine. On Linux, install `zenity` for the
best popup experience (the tkinter fallback needs `python3-tk`).

## How it works

Each agent exposes lifecycle hooks executed as shell commands:

- **Devin** — `PermissionRequest`, `PreToolUse` (`ask_user_question` input prompts), `Stop` (`~/.config/devin/config.json`)
- **Claude Code** — `PermissionRequest`, `Notification` (input/elicitation/quota
  events), `Stop` (`~/.claude/settings.json`)
- **Codex** — `PermissionRequest`, `Stop` (`~/.codex/hooks.json`)

The hook pipes a JSON payload into `ai-alerts hook <tool> <event>`, which
normalizes it, applies dedupe/snooze/frontmost suppression and fires the
platform's sound + popup + notification. Everything is logged as JSON lines
to `alerts.log`.

Note: Devin also imports Claude Code hooks by design — the engine detects
re-entrant hook invocations and drops them, so you never get duplicate or
mislabeled alerts.

## Uninstall

```sh
ai-alerts uninstall     # removes only this tool's hooks, keeps backups
pipx uninstall ai-coding-alerts    # or: rm -rf ~/.local/share/ai-coding-alerts
```

Your original configs are restorable from
`~/.config/ai-coding-alerts/backups/`.

## Caveats

- Hooks load at agent startup — already-running sessions keep their old
  behavior until restarted.
- Codex requires trusting new hooks once (`/hooks` inside codex).
- If you run agents with a bypass/never-ask permission mode, permission
  alerts are rare by definition; completion alerts still fire.
- Terminal focus for CLI agents is inferred from `TERM_PROGRAM` and is only a
  guess; frontmost suppression is therefore off by default.

## Development

```sh
git clone https://github.com/mehmetdemirr/ai-coding-alerts.git
cd ai-coding-alerts
make setup          # create .venv and install dev dependencies
make format         # apply code formatting
make check          # lint + tests
make release-check  # lint + tests + Swift compile + verified wheel build
```

If `make` is unavailable (for example on Windows), create a venv manually,
install with `pip install -e ".[dev]"`, then run `python -m pytest`,
`ruff format --check src tests` and `ruff check src tests`.

CI runs the same checks on macOS, Linux and Windows with Python 3.10/3.13,
compiles the Swift popup on macOS and verifies the wheel contents.

## Translations

Pick your language in the top-right corner. English is the source of truth;
translations live next to it as `README.<locale>.md` using ISO 639-1 codes
(the same flat layout large projects like transformers use):

- [English](README.md) (source of truth)
- [Deutsch](README.de.md)
- [Español](README.es.md)
- [Français](README.fr.md)
- [Türkçe](README.tr.md)

To add a language: copy `README.md` to `README.<locale>.md` (e.g.
`README.de.md`), translate the prose but keep commands, config keys and code
blocks as-is, then add your language to the picker at the top of every
`README*.md` file.

## License

[MIT](LICENSE)
