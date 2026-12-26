# AI Coding Alerts

<p align="right">
  <a href="README.md">English</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.es.md">Español</a> ·
  <strong>Français</strong> ·
  <a href="README.tr.md">Türkçe</a>
</p>

[![CI](https://github.com/mehmetdemirr/ai-coding-alerts/actions/workflows/ci.yml/badge.svg)](https://github.com/mehmetdemirr/ai-coding-alerts/actions/workflows/ci.yml)

Ne perdez plus jamais votre agent de codage IA de vue. **ai-coding-alerts**
déclenche un son, un grand popup toujours au premier plan et une notification
système chaque fois que votre agent **demande une permission/saisie** ou
**termine une réponse** — même lorsque vous êtes sur un autre Space de bureau,
dans une app en plein écran ou dans une fenêtre complètement différente.

Fonctionne avec **[Devin](https://devin.ai)**, **[Claude
Code](https://claude.com/claude-code)** et **[Codex
CLI](https://github.com/openai/codex)** — les trois à la fois, depuis un moteur
partagé unique. Indépendant de l'IDE : tout se passe au niveau du système
d'exploitation via les hooks de cycle de vie natifs des agents.

![Démonstration du workflow AI Coding Alerts](docs/alert-workflow-demo.gif)

[Regarder la vidéo MP4 avec le son](docs/alert-workflow-demo.mp4)

## Pourquoi

Les agents de codage IA s'interrompent régulièrement pendant des minutes
pendant que vous passez à autre chose avec alt-tab — puis attendent sans rien
faire une réponse de permission que vous n'avez jamais remarquée. Cet outil
rend cela impossible à manquer :

| Événement | Son | Grand popup | Notification |
|---|---|---|---|
| L'agent demande une permission / saisie | son d'attention | persistant — reste jusqu'à fermeture | oui |
| L'agent termine (Stop) | son de fin | se ferme automatiquement après 6 s | oui |

- **Compatible Spaces et plein écran sur macOS** — popup Swift natif au niveau
  de fenêtre de l'économiseur d'écran avec `canJoinAllSpaces`, affiché sur
  l'écran où se trouve votre souris (ou sur tous les écrans avec
  `popup_all_screens`).
- **Jamais envahissant** — ignoré lorsque vous regardez déjà l'agent,
  dédupliqué, reportable (snooze).
- **Ne bloque jamais l'agent** — les hooks se détachent instantanément et se
  déclenchent en arrière-plan.
- **Confidentialité d'abord** — le contenu des alertes n'inclut jamais votre
  code, vos commandes ou le texte de l'assistant (`include_details` est
  désactivé par défaut), tout ce qui est journalisé est expurgé des secrets,
  et toutes les données restent dans un répertoire local avec des permissions
  `0700`.

## Installation

### curl (macOS / Linux)

```sh
curl -fsSL https://raw.githubusercontent.com/mehmetdemirr/ai-coding-alerts/main/install.sh | sh
```

L'installateur préfère [pipx](https://pipx.pypa.io) et utilise sinon un venv
privé dans `~/.local/share/ai-coding-alerts` — il ne touche jamais le Python
de votre système. Après l'installation de la CLI, il exécute
`ai-alerts install`, qui enregistre des hooks dans chaque configuration
d'agent détectée.

Par défaut, il résout et installe le tag de release stable le plus récent au
lieu de la branche mutable `main`. Définissez `AI_ALERTS_REF=main` dans
l'environnement si vous voulez volontairement la version de développement.

Si `ai-alerts` n'est pas trouvé ensuite, ajoutez le répertoire bin à votre
PATH — les hooks utilisent déjà des chemins absolus, ceci sert uniquement à
l'usage interactif :

```sh
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc && source ~/.zshrc
```

### pipx / pip (toute plateforme, Windows inclus)

```sh
pipx install "git+https://github.com/mehmetdemirr/ai-coding-alerts.git@v0.7.0"
ai-alerts install
```

Utilisez un tag de release pour des installations reproductibles. Omettez
`@v0.7.0` uniquement si vous voulez volontairement la branche mutable `main`.

Nécessite Python 3.10+. Zéro dépendance à l'exécution — stdlib uniquement.

### Ce que fait l'installateur

`ai-alerts install` est **idempotent et non destructif** :

- Détecte Devin (`~/.config/devin/config.json`), Claude Code
  (`~/.claude/settings.json`) et Codex (`~/.codex/hooks.json`) — ou utilisez
  `ai-alerts install --tools claude` pour choisir.
- Fusionne les entrées de hooks dans votre configuration existante ; toutes
  les autres clés sont préservées.
- Ne remplace que les hooks précédemment installés par cet outil.
- Écrit une sauvegarde horodatée de chaque configuration touchée dans
  `~/.config/ai-coding-alerts/backups/`.
- Sur macOS, compile l'assistant popup Swift natif quand `swiftc` (Xcode
  Command Line Tools) est disponible ; sinon, revient à un popup tkinter.

Ensuite : **démarrez une nouvelle session d'agent** — les hooks se chargent au
démarrage de l'agent. Sur Codex, approuvez les hooks une fois via son flux de
revue `/hooks`.

## Utilisation

```sh
ai-alerts ui                  # ouvrir le panneau de réglages dans le navigateur
ai-alerts ui --port 8765      # utiliser un port local fixe au lieu d'un port aléatoire
ai-alerts test permission     # déclencher une alerte de permission de test
ai-alerts test complete       # déclencher une alerte de fin de test
ai-alerts status              # état de la config + installation des hooks
ai-alerts doctor              # diagnostiquer les capacités de la plateforme
ai-alerts snooze 15           # tout mettre en sourdine pendant 15 minutes
ai-alerts unsnooze
ai-alerts history 20          # journal des alertes récentes
ai-alerts sounds list         # lister les sons viraux sélectionnés
ai-alerts sounds install cevap-versene --use   # en télécharger un et l’activer
ai-alerts config              # afficher le fichier de configuration
ai-alerts config popup false  # désactiver le grand popup
ai-alerts config popup_colors.attention '"#bf3989"'   # couleur d'accent personnalisée
ai-alerts config sounds.attention "~/Music/siren.mp3" # fichier son personnalisé
```

## Interface de réglages

`ai-alerts ui` ouvre un panneau de réglages local dans votre navigateur — pas
de cloud, pas de télémétrie, juste un serveur protégé par jeton sur
`127.0.0.1` qui vit le temps de la commande. Le port est aléatoire par défaut ;
passez `--port` si vous préférez un port fixe (un nouveau jeton de sécurité
est tout de même généré à chaque lancement) :

- **Studio sonore** — choisissez des sons système par catégorie, téléversez
  vos propres fichiers audio (glisser-déposer), écoutez-les instantanément
- **Concepteur de popup** — couleurs d'accent, curseurs de largeur/hauteur,
  durées, textes de bouton/astuce, avec aperçus en direct en un clic
- **Interrupteurs de comportement** — vol de focus, suppression au premier
  plan, dedupe, interrupteurs de confidentialité
- **Éditeur de messages** — personnalisez ou localisez chaque texte d'alerte
- **État des hooks** — voyez quels agents sont branchés

Tout est enregistré instantanément dans le même `config.json` qu'utilise la
CLI.

## Configuration

La configuration se trouve dans `~/.config/ai-coding-alerts/config.json`
(`%APPDATA%\ai-coding-alerts` sous Windows). Valeurs par défaut :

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

Points clés :

- `popup_durations.attention: 0` — les popups de permission restent jusqu'à
  ce que vous les fermiez. Tout nombre positif est en secondes.
- `popup_all_screens` — duplique le popup sur chaque écran connecté.
- `focus_attention` — active l'app de l'agent quand il a besoin d'une saisie.
  Si le changement de Space vous agace, désactivez-le : le popup vient déjà à
  vous.
- `suppress_when_frontmost` — désactivé par défaut : une alerte manquée coûte
  plus cher qu'une alerte en trop, et avec des terminaux multi-onglets ou des
  apps multi-projets, l'estimation du premier plan est souvent fausse.
  Activez-le si vous préférez moins de popups en regardant l'agent.
- `include_details` — quand `true`, les messages d'alerte incluent des
  extraits expurgés de commandes/réponses. Désactivé par défaut pour la
  confidentialité.
- `messages` — remplacez n'importe quel modèle de titre/message pour la
  localisation, p. ex. `{ "messages": { "complete_title": "{label} a terminé"
  } }`.
- `popup_colors` — couleur d'accent personnalisée par catégorie en hex, p. ex.
  `{ "popup_colors": { "attention": "#bf3989" } }`.
- `popup_size` — dimensions du popup ; voyez grand : `{ "popup_size": {
  "width": 800, "height": 300 } }`.
- `popup_button` / `popup_hint` — textes de bouton et d'astuce personnalisés.
- `popup_position` — `center` (par défaut), `top` ou `bottom` de l'écran.
- `sound_volume` — volume de lecture 0.0-1.0 (macOS/Linux ; non pris en charge
  par l'API son de Windows).
- `sounds` — sons par catégorie. Utilisez les noms de sons macOS (`Ping`,
  `Glass`, `Pop`, `Hero`…), les noms de fichiers déposés dans
  `~/Library/Sounds`, ou **des chemins complets vers vos propres fichiers
  audio** — mp3, wav, aiff et m4a fonctionnent sur macOS, p. ex.
  `{ "sounds": { "attention": "~/Music/siren.mp3" } }`. Sous Linux, les
  chemins de fichiers sont joués via `paplay`/`aplay` ; sous Windows, seuls
  les fichiers `.wav` sont pris en charge (une limitation de winsound).

Pour une liste de départ, uniquement en métadonnées, de courts sons de
mèmes viraux turcs, consultez [docs/viral-sounds.md](docs/viral-sounds.md) et les
métadonnées JSON empaquetées dans [`src/ai_coding_alerts/assets/viral-sounds.json`](src/ai_coding_alerts/assets/viral-sounds.json).
Les clips audio ne sont volontairement pas inclus. Parcourez-les avec
`ai-alerts sounds list`, téléchargez-en un seul avec
`ai-alerts sounds install <sound-id>` ou utilisez les boutons de téléchargement
par clip dans `ai-alerts ui`.

![Démonstration de téléchargement sélectif de sons viraux turcs](docs/viral-sounds-demo.gif)

[MP4](docs/viral-sounds-demo.mp4)

## Prise en charge des plateformes

| Canal | macOS | Linux | Windows |
|---|---|---|---|
| Son | sons système `afplay` | sons freedesktop `paplay`/`aplay`, cloche de secours | alias système `winsound` |
| Notification | native via osascript | `notify-send` (urgence critique) | toast WinRT via PowerShell |
| Grand popup | Swift/AppKit natif (compatible Spaces) | `zenity` ou repli tkinter | tkinter |
| Suppression d'app au premier plan | oui | X11 via `xdotool` (best effort) | pas encore |

Linux et Windows sont des cibles best effort soutenues par la communauté ;
macOS est la plateforme principale éprouvée. `ai-alerts doctor` montre
exactement quels canaux sont disponibles sur votre machine. Sous Linux,
installez `zenity` pour la meilleure expérience de popup (le repli tkinter
nécessite `python3-tk`).

## Comment ça marche

Chaque agent expose des hooks de cycle de vie exécutés comme commandes shell :

- **Devin** — `PermissionRequest`, `PreToolUse` (invites de saisie `ask_user_question`), `Stop` (`~/.config/devin/config.json`)
- **Claude Code** — `PermissionRequest`, `Notification` (événements de
  saisie/élicitation/quota), `Stop` (`~/.claude/settings.json`)
- **Codex** — `PermissionRequest`, `Stop` (`~/.codex/hooks.json`)

Le hook canalise une charge JSON vers `ai-alerts hook <tool> <event>`, qui la
normalise, applique dedupe/snooze/suppression de premier plan et déclenche le
son + popup + notification de la plateforme. Tout est journalisé en lignes
JSON dans `alerts.log`.

Remarque : Devin importe aussi les hooks de Claude Code par conception — le
moteur détecte les invocations de hooks réentrantes et les abandonne, vous ne
recevez donc jamais d'alertes dupliquées ou mal étiquetées.

## Désinstallation

```sh
ai-alerts uninstall     # ne supprime que les hooks de cet outil, conserve les sauvegardes
pipx uninstall ai-coding-alerts    # ou : rm -rf ~/.local/share/ai-coding-alerts
```

Vos configurations d'origine sont restaurables depuis
`~/.config/ai-coding-alerts/backups/`.

## Mises en garde

- Les hooks se chargent au démarrage de l'agent — les sessions déjà en cours
  gardent leur ancien comportement jusqu'au redémarrage.
- Codex exige d'approuver les nouveaux hooks une fois (`/hooks` dans codex).
- Si vous exécutez des agents avec un mode de permission bypass/never-ask,
  les alertes de permission sont rares par définition ; les alertes de fin se
  déclenchent toujours.
- Le focus du terminal pour les agents CLI est déduit de `TERM_PROGRAM` et
  n'est qu'une estimation ; la suppression de premier plan est donc désactivée
  par défaut.

## Développement

```sh
git clone https://github.com/mehmetdemirr/ai-coding-alerts.git
cd ai-coding-alerts
make setup          # créer .venv et installer les dépendances de dev
make format         # appliquer le formatage du code
make check          # lint + tests
make release-check  # lint + tests + compilation Swift + build vérifié du wheel
```

Si `make` n'est pas disponible (par exemple sous Windows), créez un venv
manuellement, installez avec `pip install -e ".[dev]"`, puis exécutez
`python -m pytest`, `ruff format --check src tests` et `ruff check src tests`.

La CI exécute les mêmes vérifications sur macOS, Linux et Windows avec Python
3.10/3.13, compile le popup Swift sur macOS et vérifie le contenu du wheel.

## Traductions

Choisissez votre langue dans le coin supérieur droit. L'anglais fait foi ; les
traductions vivent à côté sous la forme `README.<locale>.md` avec des codes
ISO 639-1 (la même structure plate que de grands projets comme transformers) :

- [English](README.md) (fait foi)
- [Deutsch](README.de.md)
- [Español](README.es.md)
- [Français](README.fr.md)
- [Türkçe](README.tr.md)

Pour ajouter une langue : copiez `README.md` vers `README.<locale>.md` (p. ex.
`README.de.md`), traduisez le texte mais gardez les commandes, les clés de
configuration et les blocs de code tels quels, puis ajoutez votre langue au
sélecteur en haut de chaque fichier `README*.md`.

## Licence

[MIT](LICENSE)
