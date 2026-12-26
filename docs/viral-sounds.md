# Turkish viral meme sounds

This is a **metadata-only** sound pack: no meme audio files are vendored into
this repository. Most viral clips are excerpts from films, series, games,
streams or social media, so their rights remain with the original creators or
rightsholders. Download clips only for local, personal notification use and do
not commit the resulting audio files to a public repository.

Machine-readable metadata lives in
[`src/ai_coding_alerts/assets/viral-sounds.json`](../src/ai_coding_alerts/assets/viral-sounds.json).
The entries were verified against their source pages on 2026-12-26.

A short scripted walkthrough of the CLI and settings-UI flow:

![Selective viral sound installation demo](viral-sounds-demo.gif)

[Open the MP4 version](viral-sounds-demo.mp4) · [poster frame](viral-sounds-demo-poster.png)

## Recommended mapping

| Alert category | Recommended sound | Why |
|---|---|---|
| `attention` | **cevap versene** | Very short demand for a reply; ideal when the agent waits for input |
| `complete` | **CS 1.6 Hadi bitiriyoruz** | Short, funny “let's finish it” cue |
| `info` | **Vay canına ne diyo bu — Kemal Sunal** | Classic surprised reaction |

## Sound catalog

### Attention / input needed

| Sound | Length | Source page | Suggested filename |
|---|---:|---|---|
| cevap versene | 1.1 s | [open](https://soundboard.pro/sounds/cevap-versene-9956677b7f71/) | `viral-attention-cevap-versene.mp3` |
| CS 1.6 Hadi hadi hadi | 1.4 s | [open](https://soundboard.pro/sounds/cs-1-6-hadi-hadi-hadi-df5252022702/) | `viral-attention-cs-hadi-hadi.mp3` |
| Aç şu telefonu — Kuzey Tekinoğlu | 3.8 s | [open](https://soundboard.pro/sounds/ac-su-telefonu-kuzey-tekinoglu-910c6276090c/) | `viral-attention-ac-su-telefonu.mp3` |
| Jahrein — Hadi Olum | 3.9 s | [open](https://soundboard.pro/sounds/jahrein-hadi-olum-504ff8f2ee01/) | `viral-attention-hadi-olum.mp3` |
| Hadi ağa, bi işi de hallet ağa — Bedir | 8.0 s | [open](https://soundboard.pro/sounds/hadi-aga-hadi-aga-bi-isi-de-hallet-aga-bedir-7872ec13afad/) | `viral-attention-hadi-aga-bi-isi-hallet.mp3` |

### Complete / success

| Sound | Length | Source page | Suggested filename |
|---|---:|---|---|
| CS 1.6 Hadi bitiriyoruz | 1.5 s | [open](https://soundboard.pro/sounds/cs-1-6-hadi-bitiriyoruz-f40375527c7a/) | `viral-complete-cs-hadi-bitiriyoruz.mp3` |
| Helal olsun ulan — Recep İvedik | 1.5 s | [open](https://soundboard.pro/sounds/helal-olsun-ulan-recep-ivedik-75cbb1eda1ad/) | `viral-complete-helal-olsun-ulan.mp3` |
| Tamam reis sen tehlikesin — Altın Çocuk | 6.5 s | [open](https://soundboard.pro/sounds/tamam-reis-sen-tehlikesin-alt-n-cocuk-8bd69494dbf3/) | `viral-complete-tamam-reis-tehlikesin.mp3` |
| Bugünlük bu kadar, limitleri zorlamayalım — Kuzey Tekinoğlu | 6.7 s | [open](https://soundboard.pro/sounds/bugunluk-bu-kadar-limitleri-zorlamayal-m-kuzey-tekinoglu-6b9ee9aefe99/) | `viral-complete-bugunluk-bu-kadar.mp3` |

### Info / miscellaneous

| Sound | Length | Source page | Suggested filename |
|---|---:|---|---|
| Yetersiz bakiye | 2.6 s | [open](https://soundboard.pro/sounds/yetersiz-bakiye-sesi-d12682ba8d9e/) | `viral-info-yetersiz-bakiye.mp3` |
| Vay canına ne diyo bu — Kemal Sunal | 4.8 s | [open](https://soundboard.pro/sounds/vay-can-na-ne-diyo-bu-kemal-sunal-93e277c16cc1/) | `viral-info-vay-canina-ne-diyo.mp3` |
| Ne diyooo oğlum | 5.7 s | [open](https://soundboard.pro/sounds/ne-diyooo-oglum-31b127105483/) | `viral-info-ne-diyooo-oglum.mp3` |

## Selective installation

There is intentionally **no bulk install command**. Each clip is downloaded
only when you explicitly select it.

### From the CLI

List the catalog and see which clips are already downloaded:

```sh
ai-alerts sounds list
```

Download exactly one clip:

```sh
ai-alerts sounds install cevap-versene
```

Download one clip and activate it for its recommended category in the same
step:

```sh
ai-alerts sounds install cevap-versene --use
```

Use a clip in a different category:

```sh
ai-alerts sounds install cevap-versene --category info
```

Re-download a clip if the local file is damaged or outdated:

```sh
ai-alerts sounds install cevap-versene --force
```

Downloaded files go to `~/.config/ai-coding-alerts/sounds` on macOS/Linux and
`%APPDATA%\ai-coding-alerts\sounds` on Windows. Without `--use` or
`--category`, the command only downloads the file and prints the config command
needed to activate it.

### From the settings UI

Run:

```sh
ai-alerts ui
```

Open **Sounds → Turkish viral sounds**. Every row is independent: choose
**download** for one clip, then **play** it or choose **use** to assign it to
its recommended alert category.

### Windows note

The downloader preserves the source MP3. Windows playback requires `.wav`, so
convert the downloaded clip before using it there. On macOS/Linux the MP3 can
be used directly.

## Manual fallback

Use this path if a direct download URL stops working or if you want to control
conversion/normalization yourself.

1. Open a source page and download the MP3, or use the public `audio_url` in
   the JSON metadata.
2. Save it in the ai-coding-alerts sounds directory with the suggested
   filename:

   ```sh
   mkdir -p ~/.config/ai-coding-alerts/sounds
   # Example:
   # cp ~/Downloads/cevap-versene.mp3 \
   #   ~/.config/ai-coding-alerts/sounds/viral-attention-cevap-versene.mp3
   ```

   On Windows use `%APPDATA%\ai-coding-alerts\sounds` and convert the clip
   to `.wav` first.

3. Optional but recommended: normalize the clip for notification use. With
   ffmpeg:

   ```sh
   ffmpeg -i input.mp3 \
     -af loudnorm=I=-16:TP=-1.5:LRA=11 -ar 44100 \
     -codec:a libmp3lame -q:a 4 output.mp3
   ```

4. Either run `ai-alerts ui` and choose the file under **uploaded** sounds, or
   set the paths directly:

   ```sh
   ai-alerts config sounds.attention '"~/.config/ai-coding-alerts/sounds/viral-attention-cevap-versene.mp3"'
   ai-alerts config sounds.complete  '"~/.config/ai-coding-alerts/sounds/viral-complete-cs-hadi-bitiriyoruz.mp3"'
   ai-alerts config sounds.info      '"~/.config/ai-coding-alerts/sounds/viral-info-vay-canina-ne-diyo.mp3"'
   ```

5. Test without editing code:

   ```sh
   ai-alerts test permission
   ai-alerts test complete
   ```
