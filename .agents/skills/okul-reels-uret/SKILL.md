---
name: okul-reels-uret
description: >-
  Okulun ham ders/etkinlik videolarından ritme duyarlı, sabitlenmiş, 9:16 dikey
  ve Remotion hareketli grafikli profesyonel Instagram Reels / YouTube Shorts
  videoları üretir; yanında paylaşım metni ve etiketler de hazırlar.
---

# Okul Reels Üretim Rehberi

Kullanıcı `girdi/` klasöründeki (veya belirttiği klasördeki) videolardan Reels/Shorts üretmek istediğinde şu adımları izle:

1. **Dosyaları Kontrol Et:**
   - `girdi/` klasöründeki ham video (`.mp4`, `.mov`, vb.) ve fotoğraf (`.jpg`, `.png`, `.webp`) dosyalarını listele. Sistem video ve fotoğrafları karışık (veya sadece fotoğraf) kolajlayabilir; fotoğraflara 4 farklı yönde Ken Burns (yakınlaşma, uzaklaşma, sağa/sola kayma) animasyonu uygulanır.
   - `muzikler/katalog.json` dosyasını incele. Kullanıcı özel bir müzik belirtmediyse `uret.py` başlık, alt başlık ve `--konu` ipuçlarına göre katalogdan en uygun temadaki müziği otomatik seçer.
   - `marka/ayarlar.json` dosyasını oku (okul adı, Instagram hesabı, renkler, varsayılan süre).

2. **Parametreleri Belirle:**
   - `--baslik`: Kullanıcının istediği ana başlık (ör. `"Robotik Kodlama Atölyesi"`).
   - `--alt-baslik`: Sınıf/ders/etkinlik etiketi (ör. `"5. Sınıf STEM Dersi"`).
   - `--sure`: Belirtilmediyse `ayarlar.json` içindeki `varsayilan_sure` kullanılır.
   - `--mod`: Varsayılan `kirp` (yüz odaklı akıllı 9:16 dikey kırpma). Yatay görüntülerin hiç kesilmemesi istenirse `cerceve` (bulanık arka plan) kullan.
   - `--gecis`: Geçiş efekt paketi (`otomatik`, `dinamik`, `modern`, `eglenceli`, `sinematik`). Belirtilmezse başlık/konuya göre otomatik seçilir.
   - `--no-stabilize`: Kullanıcı çok hızlı render isterse ekle; varsayılan olarak sarsıntı giderme açıktır.
   - `--hizli-grafik`: Remotion yerine çok hızlı Pillow grafik katmanı istenirse ekle.

3. **Motoru Çalıştır:**
   - PowerShell'de `.venv\Scripts\python.exe` kullanarak doğrudan çalıştır:
     ```powershell
     .venv\Scripts\python.exe uret.py --baslik "Başlık" --alt-baslik "Alt Başlık"
     ```

4. **Sosyal Medya Metni Hazırla:**
   - Video üretimi tamamlandıktan sonra kullanıcıya çıktı dosyasının yolunu (tıklanabilir link olarak) ver.
   - Aynı zamanda videonun konusuna uygun, sıcak, okul kurumsal diline uygun **Instagram Reels açıklama metni (caption)** ve **Türkçe/okul odaklı hashtag önerileri** sun.
