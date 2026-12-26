# AI Coding Alerts

<p align="right">
  <a href="README.md">English</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <strong>Español</strong> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.tr.md">Türkçe</a>
</p>

[![CI](https://github.com/mehmetdemirr/ai-coding-alerts/actions/workflows/ci.yml/badge.svg)](https://github.com/mehmetdemirr/ai-coding-alerts/actions/workflows/ci.yml)

No vuelvas a perder de vista a tu agente de código con IA.
**ai-coding-alerts** dispara un sonido, un popup grande siempre visible y una
notificación del sistema cada vez que tu agente **necesita permiso/entrada** o
**termina una respuesta** — incluso cuando estás en otro Space de escritorio,
en una app a pantalla completa o en una ventana completamente distinta.

Funciona con **[Devin](https://devin.ai)**, **[Claude
Code](https://claude.com/claude-code)** y **[Codex
CLI](https://github.com/openai/codex)** — los tres a la vez, desde un único
motor compartido. Independiente del IDE: todo ocurre a nivel del sistema
operativo a través de los hooks de ciclo de vida nativos de los agentes.

![Demostración del flujo de AI Coding Alerts](docs/alert-workflow-demo.gif)

[Ver el MP4 con sonido](docs/alert-workflow-demo.mp4)

## Por qué

Los agentes de código con IA se pausan regularmente durante minutos mientras
cambias de ventana con alt-tab — y luego esperan inactivos una respuesta de
permiso que nunca notaste. Esta herramienta hace imposible perdérselo:

| Evento | Sonido | Popup grande | Notificación |
|---|---|---|---|
| El agente necesita permiso / entrada | sonido de atención | fijo — permanece hasta cerrarlo | sí |
| El agente termina (Stop) | sonido de finalización | se cierra automáticamente tras 6 s | sí |

- **Compatible con Spaces y pantalla completa en macOS** — popup nativo en
  Swift a nivel de ventana de salvapantallas con `canJoinAllSpaces`, mostrado
  en la pantalla donde está tu ratón (o en todas las pantallas con
  `popup_all_screens`).
- **Nunca molesto** — se omite cuando ya estás mirando al agente,
  deduplicado, posponible (snooze).
- **Nunca bloquea al agente** — los hooks se desacoplan al instante y se
  disparan en segundo plano.
- **Privacidad ante todo** — el contenido de las alertas nunca incluye tu
  código, comandos ni texto del asistente (`include_details` está desactivado
  por defecto), todo lo registrado oculta secretos, y todos los datos
  permanecen en un directorio local con permisos `0700`.

## Instalación

### curl (macOS / Linux)

```sh
curl -fsSL https://raw.githubusercontent.com/mehmetdemirr/ai-coding-alerts/main/install.sh | sh
```

El instalador prefiere [pipx](https://pipx.pypa.io) y, si no, usa un venv
privado en `~/.local/share/ai-coding-alerts` — nunca toca el Python de tu
sistema. Tras instalar la CLI ejecuta `ai-alerts install`, que registra hooks
en cada configuración de agente detectada.

Por defecto resuelve e instala la etiqueta de release estable más reciente en
lugar de la rama mutable `main`. Define `AI_ALERTS_REF=main` en el entorno si
realmente quieres la versión en desarrollo.

Si después no se encuentra `ai-alerts`, añade el directorio bin a tu PATH —
los hooks ya usan rutas absolutas, esto es solo para uso interactivo:

```sh
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc && source ~/.zshrc
```

### pipx / pip (cualquier plataforma, incl. Windows)

```sh
pipx install "git+https://github.com/mehmetdemirr/ai-coding-alerts.git@v0.7.0"
ai-alerts install
```

Usa una etiqueta de release para instalaciones reproducibles. Omite `@v0.7.0`
solo cuando realmente quieras la rama mutable `main`.

Requiere Python 3.10+. Cero dependencias en tiempo de ejecución — solo stdlib.

### Qué hace el instalador

`ai-alerts install` es **idempotente y no destructivo**:

- Detecta Devin (`~/.config/devin/config.json`), Claude Code
  (`~/.claude/settings.json`) y Codex (`~/.codex/hooks.json`) — o usa
  `ai-alerts install --tools claude` para elegir.
- Fusiona las entradas de hooks en tu configuración existente; el resto de
  claves se conservan.
- Reemplaza solo los hooks instalados previamente por esta herramienta.
- Escribe una copia de seguridad con marca de tiempo de cada configuración
  que toca en `~/.config/ai-coding-alerts/backups/`.
- En macOS, compila el helper nativo de popup en Swift cuando `swiftc` (Xcode
  Command Line Tools) está disponible; si no, recurre a un popup de tkinter.

Después: **inicia una nueva sesión del agente** — los hooks se cargan cuando
el agente arranca. En Codex, aprueba los hooks una vez mediante su flujo de
revisión `/hooks`.

## Uso

```sh
ai-alerts ui                  # abrir el panel de ajustes en el navegador
ai-alerts ui --port 8765      # usar un puerto local fijo en lugar de uno aleatorio
ai-alerts test permission     # lanzar una alerta de permiso de prueba
ai-alerts test complete       # lanzar una alerta de finalización de prueba
ai-alerts status              # estado de configuración + hooks
ai-alerts doctor              # diagnosticar capacidades de la plataforma
ai-alerts snooze 15           # silenciar todo durante 15 minutos
ai-alerts unsnooze
ai-alerts history 20          # registro de alertas recientes
ai-alerts sounds list         # listar sonidos virales seleccionados
ai-alerts sounds install cevap-versene --use   # descargar uno y activarlo
ai-alerts config              # mostrar el archivo de configuración
ai-alerts config popup false  # desactivar el popup grande
ai-alerts config popup_colors.attention '"#bf3989"'   # color de acento personalizado
ai-alerts config sounds.attention "~/Music/siren.mp3" # archivo de sonido personalizado
```

## Interfaz de ajustes

`ai-alerts ui` abre un panel de ajustes local en tu navegador — sin nube, sin
telemetría, solo un servidor protegido por token en `127.0.0.1` que vive
mientras se ejecuta el comando. El puerto es aleatorio por defecto; pasa
`--port` si prefieres uno fijo (cada inicio sigue generando un nuevo token de
seguridad):

- **Estudio de sonido** — elige sonidos del sistema por categoría, sube tus
  propios archivos de audio (arrastrar y soltar), escúchalos al instante
- **Diseñador de popups** — colores de acento, deslizadores de ancho/alto,
  duraciones, textos de botón/pista, con vistas previas en vivo de un clic
- **Interruptores de comportamiento** — robo de foco, supresión en primer
  plano, dedupe, interruptores de privacidad
- **Editor de mensajes** — personaliza o localiza cada texto de alerta
- **Estado de hooks** — mira qué agentes están conectados

Todo se guarda al instante en el mismo `config.json` que usa la CLI.

## Configuración

La configuración vive en `~/.config/ai-coding-alerts/config.json`
(`%APPDATA%\ai-coding-alerts` en Windows). Valores por defecto:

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

Aspectos destacados:

- `popup_durations.attention: 0` — los popups de permiso permanecen hasta que
  los cierres. Cualquier número positivo son segundos.
- `popup_all_screens` — refleja el popup en cada pantalla conectada.
- `focus_attention` — activa la app del agente cuando necesita entrada. Si el
  cambio de Space te molesta, desactívalo: el popup ya viene a ti.
- `suppress_when_frontmost` — desactivado por defecto: una alerta perdida
  cuesta más que una de sobra, y con terminales multipestaña o apps
  multiproyecto la suposición de primer plano suele ser errónea. Actívalo si
  prefieres menos popups mientras observas al agente.
- `include_details` — cuando es `true`, los mensajes de alerta incluyen
  fragmentos de comandos/respuestas censurados. Desactivado por defecto por
  privacidad.
- `messages` — sobrescribe cualquier plantilla de título/mensaje para
  localización, p. ej. `{ "messages": { "complete_title": "{label} terminó"
  } }`.
- `popup_colors` — color de acento personalizado por categoría en hex, p. ej.
  `{ "popup_colors": { "attention": "#bf3989" } }`.
- `popup_size` — dimensiones del popup; hazlo grande: `{ "popup_size": {
  "width": 800, "height": 300 } }`.
- `popup_button` / `popup_hint` — textos personalizados de botón y pista.
- `popup_position` — `center` (por defecto), `top` o `bottom` de la pantalla.
- `sound_volume` — volumen de reproducción 0.0-1.0 (macOS/Linux; no soportado
  por la API de sonido de Windows).
- `sounds` — sonidos por categoría. Usa nombres de sonidos de macOS (`Ping`,
  `Glass`, `Pop`, `Hero`…), nombres de archivos que hayas dejado en
  `~/Library/Sounds`, o **rutas completas a tus propios archivos de audio** —
  mp3, wav, aiff y m4a funcionan en macOS, p. ej. `{ "sounds": { "attention":
  "~/Music/siren.mp3" } }`. En Linux las rutas se reproducen vía
  `paplay`/`aplay`; en Windows solo se admiten archivos `.wav` (una
  limitación de winsound).

Para una lista inicial, solo con metadatos, de sonidos cortos de memes
virales turcos, consulta [docs/viral-sounds.md](docs/viral-sounds.md) y los
metadatos JSON empaquetados en [`src/ai_coding_alerts/assets/viral-sounds.json`](src/ai_coding_alerts/assets/viral-sounds.json).
Los clips de audio no se incluyen intencionadamente. Explóralos con
`ai-alerts sounds list`, descarga uno de forma selectiva con
`ai-alerts sounds install <sound-id>` o usa los botones de descarga por clip en
`ai-alerts ui`.

![Demostración de descarga selectiva de sonidos virales turcos](docs/viral-sounds-demo.gif)

[MP4](docs/viral-sounds-demo.mp4)

## Soporte de plataformas

| Canal | macOS | Linux | Windows |
|---|---|---|---|
| Sonido | sonidos del sistema `afplay` | sonidos freedesktop `paplay`/`aplay`, campana de respaldo | alias del sistema `winsound` |
| Notificación | nativa vía osascript | `notify-send` (urgencia crítica) | toast WinRT vía PowerShell |
| Popup grande | Swift/AppKit nativo (compatible con Spaces) | `zenity` o respaldo tkinter | tkinter |
| Supresión de app en primer plano | sí | X11 vía `xdotool` (best effort) | aún no |

Linux y Windows son objetivos best effort con soporte comunitario; macOS es la
plataforma principal probada en batalla. `ai-alerts doctor` muestra
exactamente qué canales están disponibles en tu máquina. En Linux, instala
`zenity` para la mejor experiencia de popup (el respaldo tkinter necesita
`python3-tk`).

## Cómo funciona

Cada agente expone hooks de ciclo de vida ejecutados como comandos de shell:

- **Devin** — `PermissionRequest`, `PreToolUse` (solicitudes de entrada `ask_user_question`), `Stop` (`~/.config/devin/config.json`)
- **Claude Code** — `PermissionRequest`, `Notification` (eventos de
  entrada/elicitación/cuota), `Stop` (`~/.claude/settings.json`)
- **Codex** — `PermissionRequest`, `Stop` (`~/.codex/hooks.json`)

El hook canaliza un payload JSON hacia `ai-alerts hook <tool> <event>`, que lo
normaliza, aplica dedupe/snooze/supresión de primer plano y dispara el sonido
+ popup + notificación de la plataforma. Todo se registra como líneas JSON en
`alerts.log`.

Nota: Devin también importa los hooks de Claude Code por diseño — el motor
detecta invocaciones de hook reentrantes y las descarta, así que nunca recibes
alertas duplicadas o mal etiquetadas.

## Desinstalación

```sh
ai-alerts uninstall     # elimina solo los hooks de esta herramienta, conserva las copias
pipx uninstall ai-coding-alerts    # o: rm -rf ~/.local/share/ai-coding-alerts
```

Tus configuraciones originales se pueden restaurar desde
`~/.config/ai-coding-alerts/backups/`.

## Advertencias

- Los hooks se cargan al arrancar el agente — las sesiones ya en ejecución
  mantienen su comportamiento anterior hasta reiniciarse.
- Codex requiere confiar en los nuevos hooks una vez (`/hooks` dentro de
  codex).
- Si ejecutas agentes con un modo de permisos bypass/never-ask, las alertas
  de permiso son raras por definición; las alertas de finalización siguen
  disparándose.
- El foco del terminal para agentes CLI se infiere de `TERM_PROGRAM` y es solo
  una suposición; por eso la supresión en primer plano está desactivada por
  defecto.

## Desarrollo

```sh
git clone https://github.com/mehmetdemirr/ai-coding-alerts.git
cd ai-coding-alerts
make setup          # crear .venv e instalar dependencias de desarrollo
make format         # aplicar el formato del código
make check          # lint + pruebas
make release-check  # lint + pruebas + compilación Swift + build verificado del wheel
```

Si `make` no está disponible (por ejemplo en Windows), crea un venv manualmente,
instala con `pip install -e ".[dev]"` y después ejecuta `python -m pytest`,
`ruff format --check src tests` y `ruff check src tests`.

CI ejecuta las mismas comprobaciones en macOS, Linux y Windows con Python
3.10/3.13, compila el popup Swift en macOS y verifica el contenido del wheel.

## Traducciones

Elige tu idioma en la esquina superior derecha. El inglés es la fuente de
verdad; las traducciones viven junto a él como `README.<locale>.md` con
códigos ISO 639-1 (la misma estructura plana que usan grandes proyectos como
transformers):

- [English](README.md) (fuente de verdad)
- [Deutsch](README.de.md)
- [Español](README.es.md)
- [Français](README.fr.md)
- [Türkçe](README.tr.md)

Para añadir un idioma: copia `README.md` a `README.<locale>.md` (p. ej.
`README.de.md`), traduce el texto pero mantén los comandos, las claves de
configuración y los bloques de código tal cual, y luego añade tu idioma al
selector en la parte superior de cada archivo `README*.md`.

## Licencia

[MIT](LICENSE)
