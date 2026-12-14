# Okul Reels Video Üretim Sistemi (Hibrit Motor)

Bu proje; okulunuzda çekilen ham kısa ders ve etkinlik videolarını **otomatik olarak** ritme duyarlı, sarsıntısı giderilmiş, 9:16 dikey formata uyarlanmış ve **Remotion** hareketli grafiklerle süslenmiş profesyonel **Instagram Reels / YouTube Shorts** videolarına dönüştürür.

## Klasör Yapısı
- `girdi/` → Telefonla çektiğiniz ham videoları (`.mp4`, `.mov`) ve fotoğrafları (`.jpg`, `.png`, `.webp`) buraya atın. Karışık veya sadece fotoğraflardan da 4 yönlü Ken Burns efektli kolaj üretir.
- `muzikler/` → Arka plan müziklerini (`.mp3`, `.wav`, `.m4a`) buraya koyun.
- `marka/` → `ayarlar.json` (okul adı, renkler, Instagram), `logo.png` (şeffaf logo) ve isteğe bağlı `renk.cube` (sinematik LUT).
- `cikti/` → Paylaşıma hazır `.mp4` videoları burada oluşur.
- `motor/` & `uret.py` → Python + Librosa + OpenCV + MediaPipe + FFmpeg video işleme motoru.
- `remotion/` → Hareketli başlık (`TitleOverlay`) ve kapanış (`OutroCard`) şablonları.

## Günlük Kullanım
1. Ham klipleri `girdi/` klasörüne kopyalayın.
2. Antigravity'ye şunun gibi bir komut verin:
   > *"Girdideki kliplerden 20 saniyelik bir video yap. Başlık 'Robotik Kodlama Atölyesi', alt başlık '5. Sınıf STEM Dersi' olsun."*
3. Veya terminalden doğrudan çalıştırın:
   ```powershell
   .venv\Scripts\python.exe uret.py --baslik "Robotik Kodlama Atölyesi" --alt-baslik "5. Sınıf STEM Dersi"
   ```

## Faydalı Seçenekler
- `--sure 25` → Hedef kolaj süresini saniye cinsinden ayarlar (sonuna 3 sn kapanış ekranı eklenir).
- `--mod cerceve` → Yatay klipleri kırpmak yerine bulanık arka planlı şık çerçeveye oturtur.
- `--gecis dinamik` → Geçiş efekt paketini seçer (`otomatik`, `dinamik`, `modern`, `eglenceli`, `sinematik`).
- `--no-stabilize` → Sarsıntı gidermeyi kapatarak çok daha hızlı render alır.
- `--hizli-grafik` → Remotion yerine hafif Pillow grafiklerini kullanır.
- `--muzik muzikler/sarki.mp3` → Belirli bir müzik dosyasını seçer.
