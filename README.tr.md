# AI Coding Alerts

<p align="right">
  <a href="README.md">English</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.fr.md">Français</a> ·
  <strong>Türkçe</strong>
</p>

[![CI](https://github.com/mehmetdemirr/ai-coding-alerts/actions/workflows/ci.yml/badge.svg)](https://github.com/mehmetdemirr/ai-coding-alerts/actions/workflows/ci.yml)

AI kodlama ajanını bir daha asla gözden kaçırma. **ai-coding-alerts**, ajanın
**izin/girdi istediğinde** ya da **yanıtını tamamladığında** bir ses, büyük ve
hep en üstte duran bir popup ve bir sistem bildirimi ateşler — başka bir
masaüstü Space'inde, tam ekran bir uygulamada ya da bambaşka bir pencerede
olsan bile.

**[Devin](https://devin.ai)**, **[Claude Code](https://claude.com/claude-code)**
ve **[Codex CLI](https://github.com/openai/codex)** ile çalışır — üçüyle aynı
anda, tek bir ortak motordan. IDE'den bağımsız: her şey ajanların native yaşam
döngüsü hook'ları üzerinden işletim sistemi seviyesinde gerçekleşir.

![AI Coding Alerts kullanım akışı demosu](docs/alert-workflow-demo.gif)

[Sesli MP4'ü izle](docs/alert-workflow-demo.mp4)

## Neden

AI kodlama ajanları, sen alt-tab ile başka bir yere geçtiğinde dakikalarca
duraklar — sonra hiç fark etmediğin bir izin cevabını boş yere bekleyerek
öylece durur. Bu araç bunun gözden kaçmasını imkânsız kılar:

| Olay | Ses | Büyük popup | Bildirim |
|---|---|---|---|
| Ajan izin / girdi istiyor | dikkat sesi | yapışkan — kapatana kadar kalır | evet |
| Ajan bitirdi (Stop) | tamamlanma sesi | 6 sn sonra kendiliğinden kapanır | evet |

- **macOS'ta Space'ler arası ve tam ekran farkındalığı** — ekran koruyucu
  pencere seviyesinde, `canJoinAllSpaces` destekli native Swift popup; farenin
  olduğu ekranda gösterilir (ya da `popup_all_screens` ile tüm ekranlarda).
- **Asla spam yapmaz** — zaten ajana bakıyorsan atlanır, tekilleştirilir,
  ertelenebilir (snooze).
- **Ajanı asla bloklamaz** — hook'lar anında ayrılır ve arka planda ateşlenir.
- **Önce gizlilik** — uyarı içerikleri kodunu, komutlarını ya da asistan
  metnini asla içermez (`include_details` varsayılan olarak kapalı), loglanan
  her şeyde sırlar maskelenir ve tüm veriler `0700` izinli yerel bir dizinde
  kalır.

## Kurulum

### curl (macOS / Linux)

```sh
curl -fsSL https://raw.githubusercontent.com/mehmetdemirr/ai-coding-alerts/main/install.sh | sh
```

Kurulum betiği öncelikle [pipx](https://pipx.pypa.io) kullanır, yoksa
`~/.local/share/ai-coding-alerts` altında özel bir venv kurar — sistem
Python'una asla dokunmaz. CLI'yi kurduktan sonra `ai-alerts install`
çalıştırır; bu, algılanan tüm ajan yapılandırmalarına hook'ları kaydeder.

Varsayılan olarak değişken `main` branch'i yerine en yeni kararlı release
tag'ini çözüp onu kurar. Bilinçli olarak en güncel geliştirme halini
istiyorsan ortamda `AI_ALERTS_REF=main` kullan.

Sonrasında `ai-alerts` bulunamazsa bin dizinini PATH'e ekle — hook'lar zaten
mutlak yol kullanıyor, bu sadece etkileşimli kullanım için:

```sh
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc && source ~/.zshrc
```

### pipx / pip (her platform, Windows dahil)

```sh
pipx install "git+https://github.com/mehmetdemirr/ai-coding-alerts.git@v0.7.0"
ai-alerts install
```

Tekrarlanabilir kurulum için release tag'i kullan. Yalnızca bilinçli olarak
değişken `main` branch'ini istiyorsan `@v0.7.0` kısmını çıkar.

Python 3.10+ gerekir. Sıfır çalışma zamanı bağımlılığı — sadece stdlib.

### Kurulum betiği ne yapar

`ai-alerts install` **idempotent ve zararsızdır**:

- Devin'i (`~/.config/devin/config.json`), Claude Code'u
  (`~/.claude/settings.json`) ve Codex'i (`~/.codex/hooks.json`) algılar — ya
  da `ai-alerts install --tools claude` ile kendin seç.
- Hook girdilerini mevcut yapılandırmana birleştirir; diğer tüm anahtarlar
  korunur.
- Yalnızca bu araç tarafından daha önce kurulmuş hook'ları değiştirir.
- Dokunduğu her yapılandırmanın zaman damgalı yedeğini
  `~/.config/ai-coding-alerts/backups/` içine yazar.
- macOS'ta, `swiftc` (Xcode Command Line Tools) varsa native Swift popup
  yardımcısını derler; yoksa tkinter popup'a geri düşer.

Sonra: **yeni bir ajan oturumu başlat** — hook'lar ajan başlarken yüklenir.
Codex'te hook'ları `/hooks` onay akışıyla bir kez onayla.

## Kullanım

```sh
ai-alerts ui                  # tarayıcı tabanlı ayar panelini aç
ai-alerts ui --port 8765      # rastgele yerine sabit bir yerel port kullan
ai-alerts test permission     # test izin uyarısı tetikle
ai-alerts test complete       # test tamamlanma uyarısı tetikle
ai-alerts status              # yapılandırma + hook kurulum durumu
ai-alerts doctor              # platform yeteneklerini tanıla
ai-alerts snooze 15           # her şeyi 15 dakika sustur
ai-alerts unsnooze
ai-alerts history 20          # son uyarı kayıtları
ai-alerts sounds list         # seçili viral sesleri listele
ai-alerts sounds install cevap-versene --use   # bir tanesini indir ve etkinleştir
ai-alerts config              # yapılandırma dosyasını yazdır
ai-alerts config popup false  # büyük popup'ı kapat
ai-alerts config popup_colors.attention '"#bf3989"'   # özel vurgu rengi
ai-alerts config sounds.attention "~/Music/siren.mp3" # özel ses dosyası
```

## Ayarlar Arayüzü

`ai-alerts ui` tarayıcında yerel bir ayar paneli açar — bulut yok, telemetri
yok; sadece `127.0.0.1` üzerinde token korumalı, komut çalıştığı sürece yaşayan
bir sunucu. Port varsayılan olarak rastgele seçilir; sabit bir port
istersen `--port` kullan (her açılışta yine yeni bir güvenlik token'ı üretilir):

- **Ses stüdyosu** — kategori başına sistem sesleri seç, kendi ses dosyalarını
  yükle (sürükle & bırak), anında önizle
- **Popup tasarımcısı** — vurgu renkleri, genişlik/yükseklik kaydırıcıları,
  süreler, buton/ipucu metinleri; tek tıkla canlı önizlemelerle
- **Davranış anahtarları** — odak çalma, en öndeyken bastırma, dedupe,
  gizlilik anahtarları
- **Mesaj düzenleyici** — her uyarı metnini özelleştir ya da yerelleştir
- **Hook durumu** — hangi ajanların bağlı olduğunu gör

Her şey anında CLI'nin kullandığı aynı `config.json` dosyasına kaydedilir.

## Yapılandırma

Yapılandırma `~/.config/ai-coding-alerts/config.json` içinde yaşar
(Windows'ta `%APPDATA%\ai-coding-alerts`). Varsayılanlar:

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

Öne çıkanlar:

- `popup_durations.attention: 0` — izin popup'ları sen kapatana kadar kalır.
  Pozitif bir sayı saniye demektir.
- `popup_all_screens` — popup'ı bağlı her ekrana yansıt.
- `focus_attention` — ajan girdi istediğinde ajanın uygulamasını öne getir.
  Space değişimi canını sıkıyorsa kapat: popup zaten sana geliyor.
- `suppress_when_frontmost` — varsayılan kapalı: kaçırılan bir uyarının
  maliyeti fazladan bir uyarıdan yüksektir; çok sekmeli terminallerde ya da
  çok projeli uygulamalarda "en öndeki uygulama" tahmini çoğu zaman yanlıştır.
  Ajanı izlerken daha az popup tercih ediyorsan aç.
- `include_details` — `true` olduğunda uyarı mesajları maskelenmiş komut /
  yanıt parçacıkları içerir. Gizlilik için varsayılan kapalı.
- `messages` — yerelleştirme için herhangi bir başlık/mesaj şablonunu geçersiz
  kıl, örn. `{ "messages": { "complete_title": "{label} bitirdi" } }`.
- `popup_colors` — hex olarak kategori başına özel vurgu rengi, örn.
  `{ "popup_colors": { "attention": "#bf3989" } }`.
- `popup_size` — popup boyutları; büyüt: `{ "popup_size": { "width": 800,
  "height": 300 } }`.
- `popup_button` / `popup_hint` — özel buton ve ipucu metinleri.
- `popup_position` — `center` (varsayılan), `top` ya da `bottom`.
- `sound_volume` — 0.0-1.0 arası çalma ses seviyesi (macOS/Linux; Windows ses
  API'si desteklemez).
- `sounds` — kategori başına sesler. macOS ses adları (`Ping`, `Glass`,
  `Pop`, `Hero`…), `~/Library/Sounds` içine attığın dosyaların adları ya da
  **kendi ses dosyalarının tam yolları** — mp3, wav, aiff ve m4a macOS'ta
  çalışır, örn. `{ "sounds": { "attention": "~/Music/siren.mp3" } }`.
  Linux'ta dosya yolları `paplay`/`aplay` ile çalar; Windows'ta yalnızca
  `.wav` dosyaları desteklenir (winsound sınırlaması).

Kısa Türkçe viral meme sesleri için yalnızca metadata içeren başlangıç
listesi [docs/viral-sounds.md](docs/viral-sounds.md) içinde; machine-readable
metadata da [`src/ai_coding_alerts/assets/viral-sounds.json`](src/ai_coding_alerts/assets/viral-sounds.json)
altında. Ses klipleri bilinçli olarak repoya gömülmez. Listeyi
`ai-alerts sounds list` ile görüp tek tek `ai-alerts sounds install <sound-id>`
ile indirebilir veya `ai-alerts ui` içindeki klibe özel indirme butonlarını
kullanabilirsin.

![Türkçe viral seslerin tek tek indirilmesi demosu](docs/viral-sounds-demo.gif)

[MP4](docs/viral-sounds-demo.mp4)

## Platform desteği

| Kanal | macOS | Linux | Windows |
|---|---|---|---|
| Ses | `afplay` sistem sesleri | `paplay`/`aplay` freedesktop sesleri, zil yedeği | `winsound` sistem takma adları |
| Bildirim | osascript ile native | `notify-send` (kritik öncelik) | PowerShell üzerinden WinRT toast |
| Büyük popup | native Swift/AppKit (Space uyumlu) | `zenity` ya da tkinter yedeği | tkinter |
| En öndeyken bastırma | evet | `xdotool` ile X11 (en iyi çaba) | henüz yok |

Linux ve Windows, en iyi çaba esasıyla topluluk tarafından desteklenen
hedeflerdir; macOS asıl savaş testinden geçmiş platformdur. `ai-alerts doctor`
makinende hangi kanalların kullanılabilir olduğunu aynen gösterir. Linux'ta
en iyi popup deneyimi için `zenity` kur (tkinter yedeği `python3-tk`
gerektirir).

## Nasıl çalışır

Her ajan, kabuk komutu olarak çalıştırılan yaşam döngüsü hook'ları sunar:

- **Devin** — `PermissionRequest`, `PreToolUse` (`ask_user_question` girdi soruları), `Stop` (`~/.config/devin/config.json`)
- **Claude Code** — `PermissionRequest`, `Notification` (girdi/elicitation/kota
  olayları), `Stop` (`~/.claude/settings.json`)
- **Codex** — `PermissionRequest`, `Stop` (`~/.codex/hooks.json`)

Hook, JSON yükünü `ai-alerts hook <tool> <event>` komutuna pipe'lar; komut
bunu normalize eder, dedupe/snooze/ön-planda-bastırma uygular ve platformun
ses + popup + bildirimini tetikler. Her şey `alerts.log` dosyasına JSON
satırları olarak loglanır.

Not: Devin, tasarım gereği Claude Code hook'larını da içe aktarır — motor
yeniden girişli (re-entrant) hook çağrılarını algılar ve düşürür, böylece
asla mükerrer ya da yanlış etiketli uyarı almazsın.

## Kaldırma

```sh
ai-alerts uninstall     # yalnızca bu aracın hook'larını kaldırır, yedekleri korur
pipx uninstall ai-coding-alerts    # ya da: rm -rf ~/.local/share/ai-coding-alerts
```

Özgün yapılandırmaların `~/.config/ai-coding-alerts/backups/` içinden geri
yüklenebilir.

## Dikkat edilmesi gerekenler

- Hook'lar ajan başlarken yüklenir — halihazırda çalışan oturumlar yeniden
  başlatılana kadar eski davranışlarını korur.
- Codex yeni hook'lara bir kez güvenmeyi gerektirir (codex içinde `/hooks`).
- Ajanları bypass/never-ask izin moduyla çalıştırıyorsan izin uyarıları tanım
  gereği nadirdir; tamamlanma uyarıları yine de ateşlenir.
- CLI ajanları için terminal odağı `TERM_PROGRAM`'dan tahmin edilir ve sadece
  bir tahmindir; bu yüzden ön-planda bastırma varsayılan olarak kapalıdır.

## Geliştirme

```sh
git clone https://github.com/mehmetdemirr/ai-coding-alerts.git
cd ai-coding-alerts
make setup          # .venv oluştur ve geliştirme bağımlılıklarını kur
make format         # kod formatını uygula
make check          # lint + testler
make release-check  # lint + testler + Swift derlemesi + doğrulanmış wheel build
```

`make` yoksa (örneğin Windows'ta) venv'i manuel oluştur,
`pip install -e ".[dev]"` ile kurulum yap, sonra `python -m pytest`,
`ruff format --check src tests` ve `ruff check src tests` çalıştır.

CI aynı kontrolleri macOS, Linux ve Windows'ta Python 3.10/3.13 ile
çalıştırır, macOS'ta Swift popup'ı derler ve wheel içeriğini doğrular.

## Çeviriler

Dilini sağ üst köşeden seçebilirsin. İngilizce asıl kaynaktır; çeviriler
ISO 639-1 kodlarıyla `README.<locale>.md` olarak yanında yaşar
(transformers gibi büyük projelerin kullandığı düz yapı):

- [English](README.md) (asıl kaynak)
- [Deutsch](README.de.md)
- [Español](README.es.md)
- [Français](README.fr.md)
- [Türkçe](README.tr.md)

Yeni bir dil eklemek için: `README.md` dosyasını `README.<locale>.md` olarak
kopyala (örn. `README.de.md`), düz metni çevir ama komutları, yapılandırma
anahtarlarını ve kod bloklarını aynen bırak; sonra dilini her `README*.md`
dosyasının tepesindeki seçiciye ekle.

## Lisans

[MIT](LICENSE)
