import argparse
import json
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple

from PIL import Image, ImageOps

from motor.beat_sync import analyze_beats, plan_clip_durations
from motor.clip_analyzer import (
    detect_crop_center_x,
    detect_image_crop_center_x,
    pick_best_segment,
)
from motor.compositor import (
    build_reels,
    pick_transition_preset,
    prepare_clip,
    prepare_photo,
    swap_music,
)
from motor.graphics import render_pillow_fallback, render_remotion_assets
from motor.utils import find_ffmpeg, find_ffprobe, load_config, probe_video, slugify

VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm"}
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
MEDIA_EXTS = VIDEO_EXTS | IMAGE_EXTS
AUDIO_EXTS = {".mp3", ".wav", ".m4a", ".aac", ".ogg"}


def collect_media(input_dir: Path) -> List[Path]:
    if not input_dir.exists():
        raise FileNotFoundError(f"Girdi klasörü bulunamadı: {input_dir}")
    files = sorted(
        [p for p in input_dir.iterdir() if p.is_file() and p.suffix.lower() in MEDIA_EXTS]
    )
    if not files:
        raise FileNotFoundError(f"'{input_dir}' klasöründe hiç video veya fotoğraf dosyası bulunamadı.")
    return files


def _tr_lower(text: str) -> str:
    return text.replace("İ", "i").replace("I", "ı").lower()


def print_progress(done: int, total: int, label: str = "") -> None:
    """Print an unbuffered live progress bar with percentage."""
    pct = int(round((done / float(total)) * 100)) if total > 0 else 100
    filled = int(round(pct / 5.0))
    bar = "#" * filled + "-" * (20 - filled)
    suffix = f" - {label}" if label else ""
    print(f"      [{bar}] %{pct:3d} ({done}/{total}){suffix}", flush=True)


def pick_music(music_arg: Optional[str], topic_text: str = "") -> Tuple[Optional[Path], str]:
    """Select explicit music, or auto-pick best match from muzikler/katalog.json by topic."""
    if music_arg:
        p = Path(music_arg)
        if not p.is_file():
            raise FileNotFoundError(f"Müzik dosyası bulunamadı: {p}")
        return p, "kullanıcı seçimi"

    music_dir = Path("muzikler")
    if not music_dir.exists():
        return None, ""

    catalog_path = music_dir / "katalog.json"
    norm_topic = _tr_lower(topic_text)
    if catalog_path.is_file() and norm_topic.strip():
        try:
            catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
            best_entry = None
            best_score = 0
            for entry in catalog:
                score = 0
                tema = _tr_lower(entry.get("tema", "")).replace("_", " ")
                if tema and tema in norm_topic:
                    score += 3
                for kw in entry.get("anahtar_kelimeler", []):
                    kw_l = _tr_lower(kw)
                    if kw_l in norm_topic:
                        score += 2 if " " in kw_l else 1
                cand = music_dir / entry.get("dosya", "")
                if score > best_score and cand.is_file():
                    best_score = score
                    best_entry = entry
            if best_entry is not None:
                return music_dir / best_entry["dosya"], f"otomatik tema: {best_entry.get('tema')}"
        except Exception:
            pass

    candidates = sorted(
        [p for p in music_dir.iterdir() if p.is_file() and p.suffix.lower() in AUDIO_EXTS]
    )
    if candidates:
        return candidates[0], "varsayılan"
    return None, ""


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Okul Reels Hibrit Video Üretim Motoru (FFmpeg + Python + Remotion)"
    )
    parser.add_argument("--baslik", default="", help="Ana video başlığı")
    parser.add_argument("--alt-baslik", default="", help="Üst rozet / ders veya sınıf bilgisi")
    parser.add_argument("--girdi", default="girdi", help="Ham kliplerin bulunduğu klasör")
    parser.add_argument("--muzik", default=None, help="Müzik dosyası yolu (opsiyonel; boşsa konuya göre seçilir)")
    parser.add_argument("--konu", default="", help="Otomatik müzik seçimi için ek konu/tema ipucu")
    parser.add_argument(
        "--muzik-degistir",
        default=None,
        help="Mevcut bir videonun sadece müziğini saniyeler içinde değiştir (video yeniden işlenmez)",
    )
    parser.add_argument("--cikti", default=None, help="Çıktı MP4 dosya yolu (opsiyonel)")
    parser.add_argument("--sure", type=float, default=None, help="Hedef kolaj süresi (saniye)")
    parser.add_argument(
        "--mod",
        choices=["kirp", "cerceve"],
        default="kirp",
        help="Dikey kadraj modu: kirp (akıllı kırpma) veya cerceve (bulanık arka plan)",
    )
    parser.add_argument(
        "--stabilize",
        dest="stabilize",
        action="store_true",
        default=None,
        help="Sarsıntı giderme (VidStab) açık",
    )
    parser.add_argument(
        "--no-stabilize",
        dest="stabilize",
        action="store_false",
        help="Sarsıntı giderme kapalı (daha hızlı)",
    )
    parser.add_argument(
        "--hizli-grafik",
        action="store_true",
        help="Remotion yerine hızlı Pillow grafik motorunu kullan",
    )
    parser.add_argument(
        "--gecis",
        choices=["otomatik", "dinamik", "modern", "eglenceli", "sinematik"],
        default=None,
        help="Geçiş efekt paketi (otomatik, dinamik, modern, eglenceli, sinematik)",
    )
    parser.add_argument(
        "--ayarlar",
        default="marka/ayarlar.json",
        help="Marka ayarları JSON yolu",
    )
    args = parser.parse_args()

    config = load_config(args.ayarlar)
    ffmpeg_bin = find_ffmpeg()
    ffprobe_bin = find_ffprobe()

    if args.muzik_degistir:
        src_video = Path(args.muzik_degistir)
        if not src_video.is_file():
            raise FileNotFoundError(f"Video bulunamadı: {src_video}")
        vinfo = probe_video(str(src_video), ffprobe_bin)
        total_dur = float(vinfo["duration"])
        topic_query = f"{args.baslik} {args.alt_baslik} {args.konu} {src_video.stem}".strip()
        music_path, music_reason = pick_music(args.muzik, topic_query)
        if not music_path:
            raise FileNotFoundError("Değiştirilecek müzik bulunamadı.")
        bpm, _, _, music_start_sec = analyze_beats(str(music_path), needed_duration=total_dur)
        out_path = Path(args.cikti) if args.cikti else src_video.with_name(f"{src_video.stem}_yeni_muzik.mp4")
        print(f"[1/2] Müzik analiz ediliyor: {music_path.name} ({music_reason}, {bpm:.1f} BPM, başlangıç: {music_start_sec:.1f}s)")
        print("[2/2] Video yeniden işlenmeden ses değiştiriliyor...")
        swap_music(ffmpeg_bin, src_video, music_path, out_path, total_dur, music_start_sec)
        print(f"TAMAMLANDI! Yeni müzikli video: {out_path.resolve()}")
        return

    if not args.baslik.strip():
        parser.error("--baslik parametresi gereklidir (sadece --muzik-degistir modunda opsiyoneldir).")

    media_files = collect_media(Path(args.girdi))
    topic_query = f"{args.baslik} {args.alt_baslik} {args.konu}".strip()
    music_path, music_reason = pick_music(args.muzik, topic_query)
    target_dur = float(args.sure if args.sure is not None else config.get("varsayilan_sure", 20))
    stabilize = bool(config.get("stabilizasyon", True) if args.stabilize is None else args.stabilize)
    gecis_arg = args.gecis or config.get("varsayilan_gecis", "otomatik")
    preset_name, transition_list, transition_dur = pick_transition_preset(gecis_arg, topic_query)

    if args.cikti:
        output_path = Path(args.cikti)
    else:
        stamp = datetime.now().strftime("%Y%m%d_%H%M")
        output_path = Path("cikti") / f"{stamp}_{slugify(args.baslik)}.mp4"

    print(f"[1/5] {len(media_files)} adet medya (video/fotoğraf) bulundu.", flush=True)
    print(f"      -> Geçiş paketi: {preset_name} ({transition_dur:.2f}s)", flush=True)

    beat_times: Optional[List[float]] = None
    music_start_sec = 0.0
    if music_path:
        print(f"[2/5] Müzik ritmi analiz ediliyor: {music_path.name} ({music_reason})", flush=True)
        bpm, beat_times, _, music_start_sec = analyze_beats(
            str(music_path), needed_duration=target_dur + 3.0
        )
        print(
            f"      -> Tempo: {bpm:.1f} BPM, {len(beat_times)} vuruş | "
            f"En enerjik başlangıç: {music_start_sec:.1f}s",
            flush=True,
        )
    else:
        print("[2/5] Müzik seçilmedi, eşit süreli kurgu uygulanacak.", flush=True)

    clip_durations = plan_clip_durations(
        num_clips=len(media_files),
        target_duration=target_dur,
        beat_times=beat_times,
        transition_dur=transition_dur,
    )

    work_dir = Path(tempfile.mkdtemp(prefix="reels_work_"))
    try:
        print("[3/5] Hareketli başlık ve kapanış grafikleri üretiliyor...", flush=True)
        if args.hizli_grafik:
            title_asset, outro_asset = render_pillow_fallback(
                config=config,
                title=args.baslik,
                subtitle=args.alt_baslik,
                work_dir=work_dir,
                ffmpeg_bin=ffmpeg_bin,
            )
        else:
            title_asset, outro_asset = render_remotion_assets(
                config=config,
                title=args.baslik,
                subtitle=args.alt_baslik,
                work_dir=work_dir,
            )

        print("[4/5] Medya dosyaları analiz ediliyor (akıllı 9:16 kadraj + efektler)...", flush=True)
        prepared: List[Path] = []
        actual_durations: List[float] = []
        lut_cfg = config.get("lut_yolu", "")
        lut_path = Path(lut_cfg) if lut_cfg else None
        width = int(config.get("genislik", 1080))
        height = int(config.get("yukseklik", 1920))
        fps = int(config.get("fps", 30))

        for idx, (media_path, needed_dur) in enumerate(zip(media_files, clip_durations)):
            out_clip = work_dir / f"prep_{idx}.mp4"
            if media_path.suffix.lower() in IMAGE_EXTS:
                with Image.open(media_path) as img:
                    upright = ImageOps.exif_transpose(img)
                    iw, ih = upright.size
                cx = 0.5
                if args.mod == "kirp" and iw > ih:
                    cx = detect_image_crop_center_x(str(media_path))
                prepare_photo(
                    ffmpeg_bin=ffmpeg_bin,
                    src_path=media_path,
                    out_path=out_clip,
                    work_dir=work_dir,
                    idx=idx,
                    duration=needed_dur,
                    crop_cx=cx,
                    mode=args.mod,
                    lut_path=lut_path,
                    width=width,
                    height=height,
                    fps=fps,
                )
                prepared.append(out_clip)
                actual_durations.append(needed_dur)
                print_progress(
                    idx + 1,
                    len(media_files),
                    f"Fotoğraf: {media_path.name} ({needed_dur:.1f}s)",
                )
            else:
                info = probe_video(str(media_path), ffprobe_bin)
                start_sec, seg_dur = pick_best_segment(str(media_path), needed_dur)
                seg_dur = min(seg_dur, max(0.8, info["duration"] - start_sec)) if info["duration"] > 0 else seg_dur
                cx = 0.5
                if args.mod == "kirp" and info["width"] > info["height"]:
                    cx = detect_crop_center_x(str(media_path), start_sec, seg_dur)

                prepare_clip(
                    ffmpeg_bin=ffmpeg_bin,
                    src_path=media_path,
                    out_path=out_clip,
                    work_dir=work_dir,
                    idx=idx,
                    start_sec=start_sec,
                    duration=seg_dur,
                    crop_cx=cx,
                    mode=args.mod,
                    stabilize=stabilize,
                    lut_path=lut_path,
                    width=width,
                    height=height,
                    fps=fps,
                )
                prepared.append(out_clip)
                actual_durations.append(seg_dur)
                print_progress(
                    idx + 1,
                    len(media_files),
                    f"Video: {media_path.name} ({start_sec:.1f}s-{start_sec + seg_dur:.1f}s)",
                )

        print("[5/5] Video birleştiriliyor ve son çıktı hazırlanıyor...", flush=True)
        build_reels(
            ffmpeg_bin=ffmpeg_bin,
            prepared_clips=prepared,
            clip_durations=actual_durations,
            title_asset=title_asset,
            outro_asset=outro_asset,
            output_path=output_path,
            work_dir=work_dir,
            config=config,
            music_path=music_path,
            music_start_sec=music_start_sec,
            transition_dur=transition_dur,
            transitions=transition_list,
        )
        print(f"TAMAMLANDI! Paylaşıma hazır video: {output_path.resolve()}", flush=True)
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    main()
