# ReelForge

[![Linux, macOS ve Windows testleri](https://github.com/YAF61/reelforge/actions/workflows/test.yml/badge.svg)](https://github.com/YAF61/reelforge/actions/workflows/test.yml)

ReelForge, röportaj ve podcast görüntülerinden dikey kısa videolar hazırlayan açık kaynaklı, yerel bir Agent Skill'dir. Codex, Claude Code ve Google Antigravity ile kullanılabilir; betikler doğrudan terminalden de çalışır. MP4/MOV dosyalarını analiz eder, Türkçe soru-cevap adaylarını numaralandırır ve yalnızca kullanıcı seçimi ile onayından sonra dikey MP4 üretir. Yerel ses kümelendirmesi ile yüz/ağız hareketine dayalı kadraj deneyseldir; belirsiz durumda geniş kadraja geçer.

Transkripsiyon ve video işleme kodundaki MIT kaynak atıfları [LICENSE](LICENSE) ile [THIRD_PARTY.md](THIRD_PARTY.md) dosyalarında yer alır.

## Var olan altyazıyla hızlı deneme

Elinizde bir MP4/MOV video ve ona ait SRT/VTT altyazı varsa konuşma modelini indirmeden temel akışı deneyebilirsiniz. FFmpeg ve Python 3.11 kurduktan sonra depo dizininde:

```sh
python -m pip install "pillow>=10,<14"
python reelforge.py analyze roportaj.mp4 --subtitles roportaj.srt --no-diarization --work work/roportaj
python reelforge.py render roportaj.mp4 --work work/roportaj --select 1 --plan-only
```

`work/roportaj/analysis.json` dosyasındaki önerileri ve `work/roportaj/previews/` içindeki kadrajı inceleyin. `1` yerine uygun öneri numarasını kullanın. Transkript veya kadraj hatalıysa önce düzeltin. Seçtiğiniz klibi açıkça onayladıktan sonra:

```sh
python reelforge.py render roportaj.mp4 --work work/roportaj --select 1 --approve --frame-plan work/roportaj/clips.json --out shorts/roportaj
```

Bu yol transkripsiyonu ve ses kümelendirmesini atlar. Yüz takibi isteğe bağlıdır; etkinleştirmek için `opencv-python-headless` kurun. Altyazısı olmayan video için aşağıdaki tam kurulumu kullanın.

Kurulum: macOS için `brew install ffmpeg`, Windows için `winget install ffmpeg`; Python 3.11 ortamında `pip install -r requirements-speaker.txt`. `python scripts/install_skill.py` komutu Skill'i Codex (`~/.agents/skills/reelforge`), Claude Code (`~/.claude/skills/reelforge`) ve Antigravity (`~/.gemini/config/skills/reelforge`) kişisel dizinlerine kurar. Yalnızca biri için `--agent codex`, `--agent claude` veya `--agent antigravity` kullanın. Oturumda görünmezse ajanı yeniden başlatın.

Herhangi bir terminal erişimli ajana depo bağlantısıyla birlikte şu istemi verebilirsiniz:

> `https://github.com/YAF61/reelforge` deposunu indir; Python 3.11, FFmpeg ve `requirements-speaker.txt` bağımlılıklarını kur. Kullandığın ajan için `scripts/install_skill.py --agent codex|claude|antigravity` komutunu uygun tek değerle çalıştır. `SKILL.md` dosyasını oku, `reelforge_core/scripts/check_setup.py` ile kurulumu doğrula ve kurulum yolunu göster. Skill otomatik algılanmazsa `SKILL.md` dosyasını okuyup `reelforge.py` komutlarını doğrudan kullan. Ben klipleri seçip açıkça onaylayana kadar video üretme.

```sh
python reelforge.py analyze roportaj.mp4 --work work/roportaj
python reelforge.py render roportaj.mp4 --work work/roportaj --select 1,2 --approve --out shorts/roportaj
```

Analizden sonra transkripti ve sınırları inceleyin. `--approve` yalnızca gerçek kullanıcı onayıyla kullanılmalıdır. Kaynak dosya korunur.

Kadrajı önceden görmek veya düzeltmek için `render ... --select 1 --plan-only` çalıştırın. Bu komut `work/roportaj/clips.json` ile `work/roportaj/previews/` içinde örnek kareler yazar, video üretmez ve onay gerektirmez. Dosyadaki `frame_plan` satırlarının `kind` (`fit`/`crop`) ve `focus_x` (0–1) alanlarını düzenleyebilirsiniz. Onaydan sonra `render ... --select 1 --approve --frame-plan work/roportaj/clips.json` kullanın. Kaynak video, seçim ve zaman sınırları uyuşmazsa düzenlenmiş plan reddedilir.

Altyazı varsayılanı küçük tutuldu (60 piksel). Daha küçük isterseniz render komutuna `--caption-size 48` ekleyin; aralık 36–84 pikseldir.

Özel TTF/OTF/TTC yazı tipi için `--font yol/font.ttf` kullanın. `config.example.json` üzerinden `caption_accent`, `caption_y`, `caption_outline` ve `caption_animation` (`highlight` veya `none`) ayarlanır. `--sidecars` ile üretilen ASS aynı font, boyut, kontur ve vurgu tercihini kullanır; oynatıcıda özel fontun ayrıca kurulu olması gerekir.

Örnek stil ayarları `config.example.json` içinde; `--config config.example.json` ile kullanılır. Türkçe soru ve cevap sınırlarını, konuşmacı tahminini ve kadrajı onaylamadan önce inceleyin.

Türkçe transkripsiyon varsayılandır; diğer diller için analiz komutuna `--language auto` veya dil kodu ekleyin. Uzun sessizlikler varsayılan 1,2 saniye eşiğiyle temizlenir; `--pause-threshold` ayarlanabilir. `--sidecars` SRT/ASS, `--logo logo.png` isteğe bağlı marka görseli üretir. HDR kaynak için `zscale` içeren FFmpeg gerekir; yoksa yanlış SDR etiketli video üretimi durdurulur.

BT.601 (`smpte170m`, `bt470bg`) olarak işaretli SDR kaynaklar FFmpeg `colorspace` filtresiyle Rec.709'a dönüştürülür. Desteklenmeyen renk profilleri açık hatayla durur. Renk metadata'sı olmayan kaynaklar Rec.709 varsayılır; bu tür kaynaklarda rengi görsel olarak kontrol edin.

NVIDIA CUDA varsa yerel transkripsiyon ve ses kümelendirmesi GPU'yu dener, başarısız olursa CPU'ya döner. Apple Silicon'da bu kurulumun deneysel MPS yolunu `analyze --device mps` ile seçebilirsiniz. Bu M4 Mac'te kısa ve yaklaşık bir dakikalık base-model örneklerinde CPU daha hızlı çıktığı için `auto` CPU'yu seçer. Küçük ses kodlayıcısı da bu Mac'te CPU'da daha hızlıydı.
