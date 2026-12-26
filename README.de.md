# AI Coding Alerts

<p align="right">
  <a href="README.md">English</a> ·
  <strong>Deutsch</strong> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.tr.md">Türkçe</a>
</p>

[![CI](https://github.com/mehmetdemirr/ai-coding-alerts/actions/workflows/ci.yml/badge.svg)](https://github.com/mehmetdemirr/ai-coding-alerts/actions/workflows/ci.yml)

Verpasse deinen KI-Coding-Agenten nie wieder. **ai-coding-alerts** löst einen
Sound, ein großes, immer im Vordergrund bleibendes Popup und eine
Systembenachrichtigung aus, sobald dein Agent **eine Berechtigung/Eingabe
benötigt** oder **eine Antwort abschließt** — selbst wenn du auf einem anderen
Desktop-Space, in einer Vollbild-App oder in einem völlig anderen Fenster
bist.

Funktioniert mit **[Devin](https://devin.ai)**, **[Claude
Code](https://claude.com/claude-code)** und **[Codex
CLI](https://github.com/openai/codex)** — alle drei gleichzeitig, aus einer
einzigen gemeinsamen Engine. IDE-unabhängig: Alles geschieht auf
Betriebssystemebene über die nativen Lifecycle-Hooks der Agenten.

![AI-Coding-Alerts-Workflow-Demo](docs/alert-workflow-demo.gif)

[MP4 mit Ton ansehen](docs/alert-workflow-demo.mp4)

## Warum

KI-Coding-Agenten pausieren regelmäßig minutenlang, während du per Alt-Tab
woanders bist — und warten dann untätig auf eine Berechtigungsantwort, die du
nie bemerkt hast. Dieses Tool macht es unmöglich, das zu übersehen:

| Ereignis | Sound | Großes Popup | Benachrichtigung |
|---|---|---|---|
| Agent benötigt Berechtigung / Eingabe | Aufmerksamkeits-Sound | sticky — bleibt bis zum Schließen | ja |
| Agent ist fertig (Stop) | Abschluss-Sound | schließt automatisch nach 6 s | ja |

- **Space-übergreifend & Vollbild-fähig unter macOS** — natives Swift-Popup
  auf Bildschirmschoner-Fensterebene mit `canJoinAllSpaces`, angezeigt auf dem
  Bildschirm, auf dem sich deine Maus befindet (oder auf allen Bildschirmen
  mit `popup_all_screens`).
- **Niemals aufdringlich** — wird übersprungen, wenn du den Agenten bereits
  ansiehst, dedupliziert, pausierbar (Snooze).
- **Blockiert den Agenten nie** — Hooks lösen sich sofort und feuern im
  Hintergrund.
- **Datenschutz zuerst** — Alert-Inhalte enthalten niemals deinen Code, deine
  Befehle oder Assistenten-Texte (`include_details` ist standardmäßig
  deaktiviert), alles Protokollierte wird von Secrets bereinigt, und alle
  Daten bleiben in einem lokalen Verzeichnis mit `0700`-Berechtigungen.

## Installation

### curl (macOS / Linux)

```sh
curl -fsSL https://raw.githubusercontent.com/mehmetdemirr/ai-coding-alerts/main/install.sh | sh
```

Der Installer bevorzugt [pipx](https://pipx.pypa.io) und nutzt sonst ein
privates venv in `~/.local/share/ai-coding-alerts` — er rührt dein
System-Python niemals an. Nach der Installation der CLI führt er
`ai-alerts install` aus, das Hooks in jeder erkannten Agenten-Konfiguration
registriert.

Standardmäßig löst er das neueste stabile Release-Tag auf und installiert es
statt des veränderlichen `main`-Branches. Setze `AI_ALERTS_REF=main` in der
Umgebung, wenn du bewusst den Bleeding-Edge-Stand willst.

Falls `ai-alerts` danach nicht gefunden wird, füge das bin-Verzeichnis deinem
PATH hinzu — Hooks verwenden bereits absolute Pfade, das ist nur für die
interaktive Nutzung:

```sh
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc && source ~/.zshrc
```

### pipx / pip (alle Plattformen, inkl. Windows)

```sh
pipx install "git+https://github.com/mehmetdemirr/ai-coding-alerts.git@v0.7.0"
ai-alerts install
```

Verwende ein Release-Tag für reproduzierbare Installationen. Lasse `@v0.7.0`
nur weg, wenn du bewusst den veränderlichen `main`-Branch willst.

Erfordert Python 3.10+. Null Laufzeit-Abhängigkeiten — nur stdlib.

### Was der Installer macht

`ai-alerts install` ist **idempotent und nicht-destruktiv**:

- Erkennt Devin (`~/.config/devin/config.json`), Claude Code
  (`~/.claude/settings.json`) und Codex (`~/.codex/hooks.json`) — oder wähle
  mit `ai-alerts install --tools claude` selbst.
- Fügt Hook-Einträge in deine bestehende Konfiguration ein; alle anderen
  Schlüssel bleiben erhalten.
- Ersetzt nur Hooks, die zuvor von diesem Tool installiert wurden.
- Schreibt ein zeitgestempeltes Backup jeder angefassten Konfiguration nach
  `~/.config/ai-coding-alerts/backups/`.
- Kompiliert unter macOS den nativen Swift-Popup-Helper, wenn `swiftc` (Xcode
  Command Line Tools) verfügbar ist; fällt sonst auf ein tkinter-Popup zurück.

Dann: **Starte eine neue Agenten-Sitzung** — Hooks werden beim Start des
Agenten geladen. Bei Codex musst du die Hooks einmal über den
`/hooks`-Review-Flow genehmigen.

## Verwendung

```sh
ai-alerts ui                  # browserbasiertes Einstellungspanel öffnen
ai-alerts ui --port 8765      # festen lokalen Port statt Zufallsport verwenden
ai-alerts test permission     # Test-Berechtigungsalert auslösen
ai-alerts test complete       # Test-Abschlussalert auslösen
ai-alerts status              # Konfigurations- + Hook-Installationsstatus
ai-alerts doctor              # Plattform-Fähigkeiten diagnostizieren
ai-alerts snooze 15           # alles für 15 Minuten stummschalten
ai-alerts unsnooze
ai-alerts history 20          # letzte Alert-Einträge
ai-alerts sounds list         # kuratierte Viral-Sounds auflisten
ai-alerts sounds install cevap-versene --use   # einen laden und aktivieren
ai-alerts config              # Konfigurationsdatei ausgeben
ai-alerts config popup false  # großes Popup deaktivieren
ai-alerts config popup_colors.attention '"#bf3989"'   # eigene Akzentfarbe
ai-alerts config sounds.attention "~/Music/siren.mp3" # eigene Audiodatei
```

## Einstellungs-UI

`ai-alerts ui` öffnet ein lokales Einstellungspanel in deinem Browser — keine
Cloud, keine Telemetrie, nur ein token-geschützter Server auf `127.0.0.1`, der
so lange läuft wie der Befehl. Der Port ist standardmäßig zufällig; nutze
`--port`, wenn du einen festen Port bevorzugst (bei jedem Start wird weiterhin
ein neues Sicherheitstoken erzeugt):

- **Sound-Studio** — System-Sounds pro Kategorie wählen, eigene Audiodateien
  hochladen (Drag & Drop), sofort anhören
- **Popup-Designer** — Akzentfarben, Breiten-/Höhen-Slider, Dauern,
  Button-/Hinweistexte, mit Live-Vorschauen per Klick
- **Verhaltens-Schalter** — Fokus-Diebstahl, Vordergrund-Unterdrückung,
  Dedupe, Privacy-Schalter
- **Nachrichten-Editor** — jeden Alert-Text anpassen oder lokalisieren
- **Hook-Status** — sehen, welche Agenten eingebunden sind

Alles wird sofort in dieselbe `config.json` gespeichert, die auch die CLI
verwendet.

## Konfiguration

Die Konfiguration liegt in `~/.config/ai-coding-alerts/config.json`
(`%APPDATA%\ai-coding-alerts` unter Windows). Standardwerte:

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

- `popup_durations.attention: 0` — Berechtigungs-Popups bleiben, bis du sie
  schließt. Jede positive Zahl bedeutet Sekunden.
- `popup_all_screens` — spiegelt das Popup auf jeden angeschlossenen
  Bildschirm.
- `focus_attention` — aktiviert die App des Agenten, wenn er Eingaben
  benötigt. Wenn dich der Space-Wechsel stört, schalte es aus: Das Popup
  kommt bereits zu dir.
- `suppress_when_frontmost` — standardmäßig aus: Ein verpasster Alert kostet
  mehr als ein zusätzlicher, und bei Multi-Tab-Terminals oder
  Multi-Projekt-Apps ist die Vordergrund-Schätzung oft falsch. Aktiviere es,
  wenn du beim Beobachten des Agenten weniger Popups bevorzugst.
- `include_details` — wenn `true`, enthalten Alert-Nachrichten bereinigte
  Befehls-/Antwort-Schnipsel. Aus Datenschutzgründen standardmäßig aus.
- `messages` — überschreibe beliebige Titel-/Nachrichtenvorlagen zur
  Lokalisierung, z. B. `{ "messages": { "complete_title": "{label} ist
  fertig" } }`.
- `popup_colors` — eigene Akzentfarbe pro Kategorie als Hex, z. B.
  `{ "popup_colors": { "attention": "#bf3989" } }`.
- `popup_size` — Popup-Abmessungen; mach es groß: `{ "popup_size": { "width":
  800, "height": 300 } }`.
- `popup_button` / `popup_hint` — eigene Button- und Hinweistexte.
- `popup_position` — `center` (Standard), `top` oder `bottom` des
  Bildschirms.
- `sound_volume` — Wiedergabelautstärke 0.0-1.0 (macOS/Linux; von der
  Windows-Sound-API nicht unterstützt).
- `sounds` — Sounds pro Kategorie. Verwende macOS-Soundnamen (`Ping`,
  `Glass`, `Pop`, `Hero`…), Namen von Dateien, die du in `~/Library/Sounds`
  abgelegt hast, oder **vollständige Pfade zu eigenen Audiodateien** — mp3,
  wav, aiff und m4a funktionieren unter macOS, z. B. `{ "sounds": {
  "attention": "~/Music/siren.mp3" } }`. Unter Linux werden Dateipfade über
  `paplay`/`aplay` abgespielt; unter Windows werden nur `.wav`-Dateien
  unterstützt (eine winsound-Beschränkung).

Eine reine Metadaten-Startliste mit kurzen türkischen viralen Meme-Sounds
findest du in [docs/viral-sounds.md](docs/viral-sounds.md) und in den paketierten
JSON-Metadaten unter [`src/ai_coding_alerts/assets/viral-sounds.json`](src/ai_coding_alerts/assets/viral-sounds.json).
Die Audioclips selbst werden bewusst nicht mitgeliefert. Liste sie mit
`ai-alerts sounds list`, lade einzelne Clips mit
`ai-alerts sounds install <sound-id>` oder nutze die Download-Buttons pro Clip
in `ai-alerts ui`.

![Demo zum selektiven Herunterladen türkischer Viral-Sounds](docs/viral-sounds-demo.gif)

[MP4](docs/viral-sounds-demo.mp4)

## Plattform-Unterstützung

| Kanal | macOS | Linux | Windows |
|---|---|---|---|
| Sound | `afplay`-System-Sounds | `paplay`/`aplay`-Freedesktop-Sounds, Bell-Fallback | `winsound`-System-Aliase |
| Benachrichtigung | nativ via osascript | `notify-send` (kritische Dringlichkeit) | WinRT-Toast via PowerShell |
| Großes Popup | natives Swift/AppKit (Spaces-fähig) | `zenity` oder tkinter-Fallback | tkinter |
| Vordergrund-App-Unterdrückung | ja | X11 via `xdotool` (Best Effort) | noch nicht |

Linux und Windows sind Best-Effort-Ziele mit Community-Support; macOS ist die
primäre, in der Praxis erprobte Plattform. `ai-alerts doctor` zeigt genau,
welche Kanäle auf deinem Rechner verfügbar sind. Installiere unter Linux
`zenity` für das beste Popup-Erlebnis (der tkinter-Fallback benötigt
`python3-tk`).

## Wie es funktioniert

Jeder Agent stellt Lifecycle-Hooks bereit, die als Shell-Befehle ausgeführt
werden:

- **Devin** — `PermissionRequest`, `PreToolUse` (`ask_user_question`-Eingabeaufforderungen), `Stop` (`~/.config/devin/config.json`)
- **Claude Code** — `PermissionRequest`, `Notification` (Input-/Elicitation-/
  Quota-Events), `Stop` (`~/.claude/settings.json`)
- **Codex** — `PermissionRequest`, `Stop` (`~/.codex/hooks.json`)

Der Hook leitet eine JSON-Payload in `ai-alerts hook <tool> <event>`, das sie
normalisiert, Dedupe/Snooze/Vordergrund-Unterdrückung anwendet und Sound +
Popup + Benachrichtigung der Plattform auslöst. Alles wird als JSON-Zeilen in
`alerts.log` protokolliert.

Hinweis: Devin importiert designbedingt auch Claude-Code-Hooks — die Engine
erkennt reentrante Hook-Aufrufe und verwirft sie, sodass du niemals doppelte
oder falsch beschriftete Alerts erhältst.

## Deinstallation

```sh
ai-alerts uninstall     # entfernt nur die Hooks dieses Tools, behält Backups
pipx uninstall ai-coding-alerts    # oder: rm -rf ~/.local/share/ai-coding-alerts
```

Deine ursprünglichen Konfigurationen können aus
`~/.config/ai-coding-alerts/backups/` wiederhergestellt werden.

## Einschränkungen

- Hooks werden beim Start des Agenten geladen — bereits laufende Sitzungen
  behalten ihr altes Verhalten bis zum Neustart.
- Codex erfordert einmaliges Vertrauen in neue Hooks (`/hooks` in codex).
- Wenn du Agenten mit einem Bypass-/Never-Ask-Berechtigungsmodus betreibst,
  sind Berechtigungsalerts per Definition selten; Abschlussalerts feuern
  weiterhin.
- Der Terminal-Fokus für CLI-Agenten wird aus `TERM_PROGRAM` abgeleitet und
  ist nur eine Schätzung; die Vordergrund-Unterdrückung ist daher
  standardmäßig aus.

## Entwicklung

```sh
git clone https://github.com/mehmetdemirr/ai-coding-alerts.git
cd ai-coding-alerts
make setup          # .venv erstellen und Dev-Abhängigkeiten installieren
make format         # Codeformatierung anwenden
make check          # Lint + Tests
make release-check  # Lint + Tests + Swift-Compile + verifizierter Wheel-Build
```

Wenn `make` nicht verfügbar ist (zum Beispiel unter Windows), erstelle ein venv
manuell, installiere mit `pip install -e ".[dev]"` und führe danach
`python -m pytest`, `ruff format --check src tests` sowie `ruff check src tests` aus.

CI führt dieselben Checks auf macOS, Linux und Windows mit Python 3.10/3.13
aus, kompiliert das Swift-Popup unter macOS und verifiziert den Wheel-Inhalt.

## Übersetzungen

Wähle deine Sprache oben rechts. Englisch ist die verbindliche Quelle;
Übersetzungen liegen als `README.<locale>.md` mit ISO-639-1-Codes daneben
(dieselbe flache Struktur, die große Projekte wie transformers verwenden):

- [English](README.md) (verbindliche Quelle)
- [Deutsch](README.de.md)
- [Español](README.es.md)
- [Français](README.fr.md)
- [Türkçe](README.tr.md)

Um eine Sprache hinzuzufügen: Kopiere `README.md` nach `README.<locale>.md`
(z. B. `README.de.md`), übersetze den Fließtext, aber behalte Befehle,
Konfigurationsschlüssel und Codeblöcke unverändert, und füge deine Sprache
dann der Auswahl oben in jeder `README*.md`-Datei hinzu.

## Lizenz

[MIT](LICENSE)
