import json
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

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
)
from motor.graphics import render_pillow_fallback, render_remotion_assets
from motor.utils import find_ffmpeg, find_ffprobe, load_config, probe_video, slugify
from uret import IMAGE_EXTS, VIDEO_EXTS, pick_music


def emit_progress(percent: int, step: int, total_steps: int, message: str) -> None:
    payload = json.dumps(
        {
            "percent": max(0, min(100, int(percent))),
            "step": step,
            "total_steps": total_steps,
            "message": message,
        },
        ensure_ascii=False,
    )
    print(f"PROGRESS:{payload}", flush=True)


def compute_auto_duration(num_items: int) -> float:
    if num_items <= 0:
        return 20.0
    if num_items <= 4:
        return float(max(10, num_items * 3))
    if num_items <= 12:
        return float(max(15, min(32, round(num_items * 2.2))))
    if num_items <= 22:
        return float(min(44, round(num_items * 1.9)))
    return float(min(56, round(num_items * 1.7)))


def run_job(params: Dict[str, Any]) -> Path:
    config = dict(load_config(params.get("ayarlar", "marka/ayarlar.json")))
    ffmpeg_bin = find_ffmpeg()
    ffprobe_bin = find_ffprobe()

    baslik = (params.get("baslik") or "Okul Etkinliği").strip()
    alt_baslik = (params.get("alt_baslik") or "").strip()
    konu = (params.get("konu") or "").strip()
    is_draft = bool(params.get("is_draft", False))

    girdi_dir = Path(params.get("girdi_klasoru", "girdi"))
    raw_items = params.get("media_items") or []
    resolved_items: List[Dict[str, Any]] = []
    if raw_items:
        for it in raw_items:
            p = girdi_dir / it["filename"]
            if p.is_file() and p.suffix.lower() in (VIDEO_EXTS | IMAGE_EXTS):
                resolved_items.append({**it, "path": p})
    else:
        for p in sorted(girdi_dir.iterdir()):
            if p.is_file() and p.suffix.lower() in (VIDEO_EXTS | IMAGE_EXTS):
                resolved_items.append({"filename": p.name, "path": p})

    if not resolved_items:
        raise ValueError("İşlenecek video veya fotoğraf bulunamadı.")

    # Duration
    sure_raw = params.get("sure")
    if sure_raw is None or sure_raw == "auto":
        target_dur = compute_auto_duration(len(resolved_items))
    else:
        target_dur = float(sure_raw)

    # Transitions
    topic_query = f"{baslik} {alt_baslik} {konu}".strip()
    gecis_paketi = params.get("gecis_paketi") or config.get("varsayilan_gecis", "otomatik")
    preset_name, transition_list, preset_dur = pick_transition_preset(gecis_paketi, topic_query)
    ozel_gecisler = params.get("ozel_gecisler")
    if isinstance(ozel_gecisler, list) and len(ozel_gecisler) > 0:
        transition_list = ozel_gecisler
    gecis_suresi = float(params.get("gecis_suresi") or preset_dur)

    # Quality / Draft overrides
    if is_draft:
        width, height = 360, 640
        fps = 24
        crf = 26
        encode_preset = "ultrafast"
        stabilize = False
        hizli_grafik = True
    else:
        width = int(config.get("genislik", 1080))
        height = int(config.get("yukseklik", 1920))
        fps = int(config.get("fps", 30))
        kalite = params.get("kalite", "yuksek")
        crf = 18 if kalite == "yuksek" else (21 if kalite == "dengeli" else 24)
        encode_preset = "medium" if kalite == "yuksek" else "fast"
        stabilize = bool(params.get("stabilize", config.get("stabilizasyon", True)))
        hizli_grafik = bool(params.get("hizli_grafik", False))

    config["genislik"] = width
    config["yukseklik"] = height
    config["fps"] = fps
    if "ilerleme_cubugu" in params:
        config["ilerleme_cubugu"] = bool(params["ilerleme_cubugu"])

    mod = params.get("mod", "kirp")
    foto_hareket = params.get("foto_hareket", "karisik")
    renk_iyilestirme = bool(params.get("renk_iyilestirme", config.get("renk_iyilestirme", True)))
    lut_aktif = bool(params.get("lut_aktif", True))
    lut_cfg = config.get("lut_yolu", "")
    lut_path = Path(lut_cfg) if (lut_aktif and lut_cfg) else None
    ortam_sesi = max(0.0, min(1.0, float(params.get("ortam_sesi", config.get("ortam_sesi_seviyesi", 0.0)))))

    # Output path
    if params.get("cikti_yolu"):
        output_path = Path(params["cikti_yolu"])
    else:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        suffix = "_taslak" if is_draft else ""
        output_path = Path("cikti") / f"{stamp}_{slugify(baslik)}{suffix}.mp4"

    emit_progress(5, 1, 5, f"{len(resolved_items)} medya dosyası hazırlandı ({preset_name} geçiş)")

    # Music
    muzik_modu = params.get("muzik_modu", "otomatik")
    music_path: Optional[Path] = None
    music_start_sec = 0.0
    beat_times: Optional[List[float]] = None

    if muzik_modu != "muziksiz":
        muzik_dosya = params.get("muzik_dosya")
        explicit = str(Path("muzikler") / muzik_dosya) if (muzik_modu == "secili" and muzik_dosya) else None
        music_path, music_reason = pick_music(explicit, topic_query)
        if music_path:
            emit_progress(10, 2, 5, f"Müzik ritmi analiz ediliyor: {music_path.name} ({music_reason})")
            bpm, beat_times, audio_dur, auto_start = analyze_beats(
                str(music_path), needed_duration=target_dur + 3.0
            )
            manual_start = params.get("muzik_baslangic")
            if manual_start is not None and manual_start != "" and manual_start != "auto":
                music_start_sec = max(0.0, min(max(0.0, audio_dur - 3.0), float(manual_start)))
                beat_times = None
            else:
                music_start_sec = auto_start
            emit_progress(14, 2, 5, f"Tempo: {bpm:.1f} BPM | Başlangıç: {music_start_sec:.1f}s")

    clip_durations = plan_clip_durations(
        num_clips=len(resolved_items),
        target_duration=target_dur,
        beat_times=beat_times,
        transition_dur=gecis_suresi,
    )

    work_dir = Path(tempfile.mkdtemp(prefix="reels_studio_"))
    try:
        remotion_ready = (
            (Path("remotion") / "node_modules").is_dir()
            and shutil.which("npx.cmd" if shutil.os.name == "nt" else "npx") is not None
        )
        if not hizli_grafik and not remotion_ready:
            emit_progress(17, 3, 5, "Remotion bulunamadı, dahili hızlı grafik motoru kullanılıyor...")
            hizli_grafik = True

        emit_progress(18, 3, 5, "Başlık ve kapanış grafikleri üretiliyor...")
        if hizli_grafik:
            title_asset, outro_asset = render_pillow_fallback(
                config=config,
                title=baslik,
                subtitle=alt_baslik,
                work_dir=work_dir,
                ffmpeg_bin=ffmpeg_bin,
            )
        else:
            title_asset, outro_asset = render_remotion_assets(
                config=config,
                title=baslik,
                subtitle=alt_baslik,
                work_dir=work_dir,
            )

        emit_progress(26, 4, 5, "Medya dosyaları işleniyor...")
        prepared: List[Path] = []
        actual_durations: List[float] = []
        keep_audio = ortam_sesi > 0.01
        prep_preset = "ultrafast" if is_draft else "fast"
        total_items = len(resolved_items)

        for idx, (item, auto_dur) in enumerate(zip(resolved_items, clip_durations)):
            media_path: Path = item["path"]
            out_clip = work_dir / f"prep_{idx}.mp4"
            req_dur = float(item["duration"]) if item.get("duration") else auto_dur

            if media_path.suffix.lower() in IMAGE_EXTS:
                with Image.open(media_path) as img:
                    upright = ImageOps.exif_transpose(img)
                    iw, ih = upright.size
                cx = 0.5
                if mod == "kirp" and iw > ih:
                    cx = detect_image_crop_center_x(str(media_path))
                prepare_photo(
                    ffmpeg_bin=ffmpeg_bin,
                    src_path=media_path,
                    out_path=out_clip,
                    work_dir=work_dir,
                    idx=idx,
                    duration=req_dur,
                    crop_cx=cx,
                    mode=mod,
                    photo_motion=foto_hareket,
                    lut_path=lut_path,
                    renk_iyilestirme=renk_iyilestirme,
                    keep_audio=keep_audio,
                    encode_preset=prep_preset,
                    width=width,
                    height=height,
                    fps=fps,
                )
                prepared.append(out_clip)
                actual_durations.append(req_dur)
            else:
                info = probe_video(str(media_path), ffprobe_bin)
                if item.get("start_sec") is not None and item.get("start_sec") != "":
                    start_sec = max(0.0, float(item["start_sec"]))
                    seg_dur = req_dur
                else:
                    start_sec, seg_dur = pick_best_segment(str(media_path), req_dur)

                if info["duration"] > 0:
                    start_sec = min(start_sec, max(0.0, info["duration"] - 0.8))
                    seg_dur = min(seg_dur, max(0.8, info["duration"] - start_sec))

                cx = 0.5
                if mod == "kirp" and info["width"] > info["height"]:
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
                    mode=mod,
                    stabilize=stabilize,
                    lut_path=lut_path,
                    renk_iyilestirme=renk_iyilestirme,
                    keep_audio=keep_audio,
                    has_audio=bool(info.get("has_audio", False)),
                    encode_preset=prep_preset,
                    width=width,
                    height=height,
                    fps=fps,
                )
                prepared.append(out_clip)
                actual_durations.append(seg_dur)

            pct = 26 + int(round(((idx + 1) / float(total_items)) * 56))
            emit_progress(pct, 4, 5, f"İşlendi ({idx + 1}/{total_items}): {media_path.name}")

        emit_progress(86, 5, 5, "Geçişler, logo, ses miksajı ve final çıktı birleştiriliyor...")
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
            transition_dur=gecis_suresi,
            transitions=transition_list,
            width=width,
            height=height,
            fps=fps,
            crf=crf,
            encode_preset=encode_preset,
            ortam_sesi=ortam_sesi,
        )
        emit_progress(100, 5, 5, f"Tamamlandı: {output_path.name}")
        return output_path
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        raise SystemExit("Kullanım: python -m motor.worker <params.json>")
    params_path = Path(sys.argv[1])
    params_data = json.loads(params_path.read_text(encoding="utf-8"))
    result_path = run_job(params_data)
    print(f"RESULT:{result_path.resolve()}", flush=True)
