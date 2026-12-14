import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageOps

from motor.utils import no_window_kwargs, probe_video

TRANSITION_PRESETS: Dict[str, Dict[str, Any]] = {
    "dinamik": {
        "duration": 0.24,
        "transitions": [
            "zoomin",
            "hblur",
            "slideleft",
            "fadewhite",
            "smoothup",
            "slideup",
            "hblur",
            "zoomin",
            "smoothleft",
            "fadewhite",
        ],
    },
    "modern": {
        "duration": 0.30,
        "transitions": [
            "smoothleft",
            "zoomin",
            "smoothup",
            "hblur",
            "diagtl",
            "dissolve",
            "wipeleft",
            "smoothright",
        ],
    },
    "eglenceli": {
        "duration": 0.30,
        "transitions": [
            "circleopen",
            "zoomin",
            "slideup",
            "fadewhite",
            "radial",
            "smoothleft",
            "slideleft",
            "dissolve",
        ],
    },
    "sinematik": {
        "duration": 0.48,
        "transitions": [
            "fade",
            "dissolve",
            "fadeblack",
            "smoothright",
            "fade",
            "smoothleft",
            "dissolve",
        ],
    },
}

ALL_XFADE_EFFECTS = [
    "zoomin",
    "hblur",
    "slideleft",
    "slideup",
    "smoothleft",
    "smoothright",
    "smoothup",
    "fadewhite",
    "fadeblack",
    "fade",
    "dissolve",
    "diagtl",
    "circleopen",
    "radial",
    "wipeleft",
]


def pick_transition_preset(
    preset_name: str = "otomatik", topic_text: str = ""
) -> Tuple[str, List[str], float]:
    """Return (preset_name, transition_list, transition_duration) for the given preset or topic."""
    key = (preset_name or "otomatik").strip().lower()
    if key in TRANSITION_PRESETS:
        p = TRANSITION_PRESETS[key]
        return key, list(p["transitions"]), float(p["duration"])

    norm = topic_text.replace("İ", "i").replace("I", "ı").lower()
    sinematik_kw = (
        "tören", "anma", "29 ekim", "10 kasım", "19 mayıs", "18 mart",
        "mezuniyet", "şiir", "kitap", "kütüphane", "resim", "sanat", "sergi",
    )
    dinamik_kw = (
        "robotik", "kodlama", "stem", "pergel", "bilişim", "teknoloji",
        "deney", "fen", "yarışma", "spor", "turnuva", "maker", "bilim",
    )
    eglenceli_kw = (
        "şenlik", "gezi", "piknik", "bahçe", "oyun", "eğlence",
        "23 nisan", "kermes", "kulüp",
    )

    if any(k in norm for k in sinematik_kw):
        chosen = "sinematik"
    elif any(k in norm for k in dinamik_kw):
        chosen = "dinamik"
    elif any(k in norm for k in eglenceli_kw):
        chosen = "eglenceli"
    else:
        chosen = "modern"

    p = TRANSITION_PRESETS[chosen]
    return chosen, list(p["transitions"]), float(p["duration"])


def _get_color_filter(
    work_dir: Path, lut_path: Optional[Path], renk_iyilestirme: bool = True
) -> str:
    if lut_path and lut_path.is_file():
        local_lut = work_dir / "renk.cube"
        if not local_lut.exists():
            shutil.copy2(lut_path, local_lut)
        return "lut3d=file=renk.cube,vignette=PI/6"
    if not renk_iyilestirme:
        return "null"
    return (
        "eq=contrast=1.07:saturation=1.14:brightness=0.015,"
        "unsharp=3:3:0.35:3:3:0.0,vignette=PI/6"
    )


def prepare_clip(
    ffmpeg_bin: str,
    src_path: Path,
    out_path: Path,
    work_dir: Path,
    idx: int,
    start_sec: float,
    duration: float,
    crop_cx: float,
    mode: str = "kirp",
    stabilize: bool = True,
    lut_path: Optional[Path] = None,
    renk_iyilestirme: bool = True,
    keep_audio: bool = False,
    has_audio: bool = False,
    encode_preset: str = "fast",
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
) -> None:
    """Trim, stabilize (optional), vertically frame (9:16), and color-grade one clip."""
    src_abs = str(src_path.resolve())
    trimmed_path = work_dir / f"trim_{idx}.mp4"

    if mode == "cerceve":
        frame_filter = (
            f"split[bg][fg];"
            f"[bg]scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},boxblur=24:6,eq=brightness=-0.08[bgb];"
            f"[fg]scale={width}:{height}:force_original_aspect_ratio=decrease[fgs];"
            f"[bgb][fgs]overlay=(W-w)/2:(H-h)/2"
        )
    else:
        frame_filter = (
            f"scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height}:x='(iw-{width})*{crop_cx:.3f}':y='(ih-{height})/2'"
        )

    color_filter = _get_color_filter(work_dir, lut_path, renk_iyilestirme)
    vf_base = f"{frame_filter},{color_filter},fps={fps},setsar=1,format=yuv420p"

    if keep_audio:
        if has_audio:
            cmd_trim = [
                ffmpeg_bin,
                "-y",
                "-ss",
                f"{start_sec:.3f}",
                "-t",
                f"{duration:.3f}",
                "-i",
                src_abs,
                "-vf",
                vf_base,
                "-af",
                f"aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur={duration:.3f},atrim=0:{duration:.3f},asetpts=PTS-STARTPTS",
                "-c:v",
                "libx264",
                "-preset",
                encode_preset,
                "-crf",
                "17",
                "-c:a",
                "aac",
                "-ar",
                "48000",
                "-ac",
                "2",
                "-b:a",
                "192k",
                str(trimmed_path.resolve()),
            ]
        else:
            cmd_trim = [
                ffmpeg_bin,
                "-y",
                "-ss",
                f"{start_sec:.3f}",
                "-t",
                f"{duration:.3f}",
                "-i",
                src_abs,
                "-f",
                "lavfi",
                "-t",
                f"{duration:.3f}",
                "-i",
                "anullsrc=r=48000:cl=stereo",
                "-vf",
                vf_base,
                "-map",
                "0:v",
                "-map",
                "1:a",
                "-c:v",
                "libx264",
                "-preset",
                encode_preset,
                "-crf",
                "17",
                "-c:a",
                "aac",
                "-ar",
                "48000",
                "-ac",
                "2",
                "-b:a",
                "192k",
                str(trimmed_path.resolve()),
            ]
    else:
        cmd_trim = [
            ffmpeg_bin,
            "-y",
            "-ss",
            f"{start_sec:.3f}",
            "-t",
            f"{duration:.3f}",
            "-i",
            src_abs,
            "-vf",
            vf_base,
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            encode_preset,
            "-crf",
            "17",
            str(trimmed_path.resolve()),
        ]
    subprocess.run(cmd_trim, cwd=str(work_dir.resolve()), check=True, capture_output=True, **no_window_kwargs())

    if not stabilize:
        shutil.move(str(trimmed_path), str(out_path))
        return

    trf_name = f"trf_{idx}.trf"
    cmd_detect = [
        ffmpeg_bin,
        "-y",
        "-i",
        trimmed_path.name,
        "-vf",
        f"vidstabdetect=shakiness=5:accuracy=15:result={trf_name}",
        "-f",
        "null",
        "-",
    ]
    subprocess.run(cmd_detect, cwd=str(work_dir.resolve()), check=True, capture_output=True, **no_window_kwargs())

    cmd_transform = [
        ffmpeg_bin,
        "-y",
        "-i",
        trimmed_path.name,
        "-vf",
        f"vidstabtransform=smoothing=10:zoom=2:input={trf_name},unsharp=5:5:0.35:3:3:0.0,format=yuv420p",
        "-map",
        "0:v",
    ]
    if keep_audio:
        cmd_transform.extend(["-map", "0:a", "-c:a", "copy"])
    cmd_transform.extend(
        [
            "-c:v",
            "libx264",
            "-preset",
            encode_preset,
            "-crf",
            "17",
            str(out_path.resolve()),
        ]
    )
    subprocess.run(cmd_transform, cwd=str(work_dir.resolve()), check=True, capture_output=True, **no_window_kwargs())


def prepare_photo(
    ffmpeg_bin: str,
    src_path: Path,
    out_path: Path,
    work_dir: Path,
    idx: int,
    duration: float,
    crop_cx: float,
    mode: str = "kirp",
    photo_motion: str = "karisik",
    lut_path: Optional[Path] = None,
    renk_iyilestirme: bool = True,
    keep_audio: bool = False,
    encode_preset: str = "fast",
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
) -> None:
    """Convert a photo (EXIF fix, 9:16 framing, configurable Ken Burns motion) into a video segment."""
    photo_png = work_dir / f"photo_{idx}.png"
    with Image.open(src_path) as img:
        upright = ImageOps.exif_transpose(img).convert("RGB")
        upright.save(photo_png, format="PNG")

    frames = max(1, int(round(duration * fps)))
    color_filter = _get_color_filter(work_dir, lut_path, renk_iyilestirme)

    if mode == "cerceve" or photo_motion == "sabit":
        if mode == "cerceve":
            base_vf = (
                f"split[bg][fg];"
                f"[bg]scale={width}:{height}:force_original_aspect_ratio=increase,"
                f"crop={width}:{height},boxblur=24:6,eq=brightness=-0.08[bgb];"
                f"[fg]scale={width}:{height}:force_original_aspect_ratio=decrease[fgs];"
                f"[bgb][fgs]overlay=(W-w)/2:(H-h)/2,"
            )
        else:
            base_vf = (
                f"scale={width}:{height}:force_original_aspect_ratio=increase,"
                f"crop={width}:{height}:x='(iw-{width})*{crop_cx:.3f}':y='(ih-{height})/2',"
            )
        vf = f"{base_vf}{color_filter},fps={fps},setsar=1,format=yuv420p"
        inputs = ["-loop", "1", "-t", f"{duration:.3f}", "-i", photo_png.name]
        extra_t: List[str] = []
    else:
        w2, h2 = width * 2, height * 2
        den = max(1, frames - 1)
        if photo_motion == "yakinlas":
            motion_idx = 0
        elif photo_motion == "uzaklas":
            motion_idx = 1
        else:
            motion_idx = idx % 4

        if motion_idx == 0:
            zp_expr = f"z='1+0.09*on/{den}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        elif motion_idx == 1:
            zp_expr = f"z='1.09-0.09*on/{den}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        elif motion_idx == 2:
            zp_expr = f"z='1.08':x='(iw-iw/zoom)*(0.25+0.50*on/{den})':y='ih/2-(ih/zoom/2)'"
        else:
            zp_expr = f"z='1.08':x='(iw-iw/zoom)*(0.75-0.50*on/{den})':y='ih/2-(ih/zoom/2)'"

        vf = (
            f"scale={w2}:{h2}:force_original_aspect_ratio=increase,"
            f"crop={w2}:{h2}:x='(iw-{w2})*{crop_cx:.3f}':y='(ih-{h2})/2',"
            f"zoompan={zp_expr}:d={frames}:s={width}x{height}:fps={fps},"
            f"{color_filter},setsar=1,format=yuv420p"
        )
        inputs = ["-i", photo_png.name]
        extra_t = ["-t", f"{duration:.3f}"]

    if keep_audio:
        inputs.extend(["-f", "lavfi", "-t", f"{duration:.3f}", "-i", "anullsrc=r=48000:cl=stereo"])
        cmd = [
            ffmpeg_bin,
            "-y",
            *inputs,
            "-filter_complex",
            f"[0:v]{vf}[vout]",
            "-map",
            "[vout]",
            "-map",
            "1:a",
            *extra_t,
            "-c:v",
            "libx264",
            "-preset",
            encode_preset,
            "-crf",
            "17",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-b:a",
            "192k",
            str(out_path.resolve()),
        ]
    else:
        cmd = [
            ffmpeg_bin,
            "-y",
            *inputs,
            "-vf",
            vf,
            *extra_t,
            "-c:v",
            "libx264",
            "-preset",
            encode_preset,
            "-crf",
            "17",
            "-pix_fmt",
            "yuv420p",
            str(out_path.resolve()),
        ]

    subprocess.run(cmd, cwd=str(work_dir.resolve()), check=True, capture_output=True, **no_window_kwargs())


def _stitch_group(
    ffmpeg_bin: str,
    clips: List[Path],
    durations: List[float],
    out_path: Path,
    transition_dur: float,
    transitions: Optional[List[str]] = None,
    trans_offset: int = 0,
    with_audio: bool = False,
    encode_preset: str = "fast",
) -> float:
    """Stitch up to ~8 clips with xfade (and acrossfade if with_audio) and return total duration."""
    n = len(clips)
    if n == 1:
        shutil.copy2(clips[0], out_path)
        return durations[0]

    trans_list = transitions or TRANSITION_PRESETS["modern"]["transitions"]
    inputs = []
    for cp in clips:
        inputs.extend(["-i", str(cp.resolve())])

    filter_parts = []
    prev_v = "[0:v]"
    prev_a = "[0:a]"
    elapsed = durations[0]
    for i in range(1, n):
        offset = max(0.2, elapsed - transition_dur)
        trans = trans_list[(trans_offset + i - 1) % len(trans_list)]
        out_v = f"[vx{i}]" if i < n - 1 else "[vout]"
        filter_parts.append(
            f"{prev_v}[{i}:v]xfade=transition={trans}:duration={transition_dur:.3f}:offset={offset:.3f}{out_v}"
        )
        prev_v = out_v
        if with_audio:
            out_a = f"[ax{i}]" if i < n - 1 else "[aout]"
            filter_parts.append(
                f"{prev_a}[{i}:a]acrossfade=d={transition_dur:.3f}:c1=tri:c2=tri{out_a}"
            )
            prev_a = out_a
        elapsed = offset + durations[i]

    cmd_stitch = [
        ffmpeg_bin,
        "-y",
        *inputs,
        "-filter_complex",
        ";".join(filter_parts),
        "-map",
        "[vout]",
    ]
    if with_audio:
        cmd_stitch.extend(["-map", "[aout]", "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k"])
    cmd_stitch.extend(
        [
            "-c:v",
            "libx264",
            "-preset",
            encode_preset,
            "-crf",
            "17",
            "-pix_fmt",
            "yuv420p",
            str(out_path.resolve()),
        ]
    )
    subprocess.run(cmd_stitch, check=True, capture_output=True, **no_window_kwargs())
    return elapsed


def _logo_overlay_expr(konum: str, scale_f: float) -> str:
    mx = max(14, int(round(44 * scale_f)))
    top_y = max(36, int(round(105 * scale_f)))
    bot_y = max(48, int(round(140 * scale_f)))
    if konum == "sag_ust":
        return f"x=W-w-{mx}:y={top_y}"
    if konum == "sol_alt":
        return f"x={mx}:y=H-h-{bot_y}"
    if konum == "sag_alt":
        return f"x=W-w-{mx}:y=H-h-{bot_y}"
    return f"x={mx}:y={top_y}"


def build_reels(
    ffmpeg_bin: str,
    prepared_clips: List[Path],
    clip_durations: List[float],
    title_asset: Path,
    outro_asset: Path,
    output_path: Path,
    work_dir: Path,
    config: Dict[str, Any],
    music_path: Optional[Path] = None,
    music_start_sec: float = 0.0,
    transition_dur: float = 0.35,
    transitions: Optional[List[str]] = None,
    outro_dur: float = 3.0,
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
    crf: int = 18,
    encode_preset: str = "medium",
    ortam_sesi: float = 0.0,
) -> None:
    """Stitch clips, overlay title/logo/progress, crossfade into outro, and mix 48kHz stereo audio."""
    n = len(prepared_clips)
    if n == 0:
        raise ValueError("İşlenecek klip bulunamadı.")

    trans_list = transitions or TRANSITION_PRESETS["modern"]["transitions"]
    with_audio = ortam_sesi > 0.01
    scale_f = width / 1080.0
    prep_preset = "ultrafast" if encode_preset == "ultrafast" else "fast"

    # 1. Stitch main collage with xfade (chunked to keep RAM low on 30+ clips)
    stitched_path = work_dir / "stitched.mp4"
    chunk_size = 8
    if n <= chunk_size:
        total_main_dur = _stitch_group(
            ffmpeg_bin,
            prepared_clips,
            clip_durations,
            stitched_path,
            transition_dur,
            transitions=trans_list,
            with_audio=with_audio,
            encode_preset=prep_preset,
        )
    else:
        batch_paths: List[Path] = []
        batch_durations: List[float] = []
        for b_idx, start in enumerate(range(0, n, chunk_size)):
            end = min(n, start + chunk_size)
            batch_out = work_dir / f"batch_{b_idx}.mp4"
            dur = _stitch_group(
                ffmpeg_bin,
                prepared_clips[start:end],
                clip_durations[start:end],
                batch_out,
                transition_dur,
                transitions=trans_list,
                trans_offset=start,
                with_audio=with_audio,
                encode_preset=prep_preset,
            )
            batch_paths.append(batch_out)
            batch_durations.append(dur)
        total_main_dur = _stitch_group(
            ffmpeg_bin,
            batch_paths,
            batch_durations,
            stitched_path,
            transition_dur,
            transitions=trans_list,
            with_audio=with_audio,
            encode_preset=prep_preset,
        )

    # 2. Overlay Title + configurable corner logo + slim progress bar
    branded_main = work_dir / "branded_main.mp4"
    title_is_png = title_asset.suffix.lower() == ".png"
    title_dur = min(3.5, max(1.0, total_main_dur - 0.25))

    overlay_inputs = ["-i", str(stitched_path.resolve())]
    if title_is_png:
        overlay_inputs.extend(
            ["-loop", "1", "-framerate", str(fps), "-t", f"{title_dur:.3f}", "-i", str(title_asset.resolve())]
        )
    else:
        overlay_inputs.extend(["-i", str(title_asset.resolve())])
    input_count = 2

    logo_path = Path(config.get("logo_yolu", "marka/logo.png"))
    show_logo = bool(config.get("logo_goster", True)) and logo_path.is_file()
    logo_idx = -1
    if show_logo:
        logo_idx = input_count
        overlay_inputs.extend(["-i", str(logo_path.resolve())])
        input_count += 1

    fc = ["[0:v]setpts=PTS-STARTPTS[vm]"]
    if title_is_png:
        fade_out_st = max(0.35, title_dur - 0.3)
        fc.append(
            f"[1:v]scale={width}:{height},format=rgba,"
            f"fade=t=in:st=0:d=0.3:alpha=1,fade=t=out:st={fade_out_st:.3f}:d=0.3:alpha=1,"
            "setpts=PTS-STARTPTS+0.15/TB[vt]"
        )
        fc.append("[vm][vt]overlay=0:0:eof_action=pass[vtit]")
    else:
        fc.append(f"[1:v]scale={width}:{height},setpts=PTS-STARTPTS+0.15/TB[vt]")
        fc.append("[vm][vt]overlay=0:0:eof_action=pass[vtit]")

    cur = "[vtit]"
    if show_logo:
        logo_size = max(36, int(round(int(config.get("logo_boyutu", 156)) * scale_f)))
        logo_alpha = max(0.2, min(1.0, float(config.get("logo_opaklik", 0.94))))
        pos_expr = _logo_overlay_expr(config.get("logo_konumu", "sol_ust"), scale_f)
        fc.append(f"[{logo_idx}:v]scale={logo_size}:-1,format=rgba,colorchannelmixer=aa={logo_alpha:.2f}[lg]")
        fc.append(f"{cur}[lg]overlay={pos_expr}[vlog]")
        cur = "[vlog]"

    if config.get("ilerleme_cubugu", True):
        bar_color = config.get("ikincil_renk", "#E3A82B")
        bar_h = max(4, int(round(8 * scale_f)))
        bar_idx = input_count
        overlay_inputs.extend(
            [
                "-f",
                "lavfi",
                "-i",
                f"color=c={bar_color}@0.95:s={width}x{bar_h}:r={fps}:d={total_main_dur:.3f}",
            ]
        )
        input_count += 1
        fc.append(
            f"{cur}[{bar_idx}:v]overlay=x='-W+(W*(t/{total_main_dur:.3f}))':y=H-{bar_h}:shortest=1[vfin]"
        )
        cur = "[vfin]"
    else:
        fc.append(f"{cur}null[vfin]")

    cmd_brand = [
        ffmpeg_bin,
        "-y",
        *overlay_inputs,
        "-filter_complex",
        ";".join(fc),
        "-map",
        "[vfin]",
    ]
    if with_audio:
        cmd_brand.extend(["-map", "0:a", "-c:a", "copy"])
    cmd_brand.extend(
        [
            "-c:v",
            "libx264",
            "-preset",
            prep_preset,
            "-crf",
            "17",
            "-pix_fmt",
            "yuv420p",
            str(branded_main.resolve()),
        ]
    )
    subprocess.run(cmd_brand, check=True, capture_output=True, **no_window_kwargs())

    # 3. Smooth crossfade into outro + 48kHz stereo normalized audio (+ optional ambient mix)
    actual_main_dur = probe_video(str(branded_main)).get("duration") or total_main_dur
    actual_outro_dur = probe_video(str(outro_asset)).get("duration") or outro_dur
    outro_fade = min(0.4, max(0.15, actual_main_dur * 0.25))
    outro_offset = max(0.5, actual_main_dur - outro_fade)
    total_final_dur = outro_offset + actual_outro_dur
    output_path.parent.mkdir(parents=True, exist_ok=True)

    final_inputs = [
        "-i",
        str(branded_main.resolve()),
        "-i",
        str(outro_asset.resolve()),
    ]
    final_fc = [
        f"[0:v]scale={width}:{height},setsar=1,fps={fps},settb=1/15360,format=yuv420p[v0]",
        f"[1:v]scale={width}:{height},setsar=1,fps={fps},settb=1/15360,format=yuv420p[v1]",
        f"[v0][v1]xfade=transition=fade:duration={outro_fade:.2f}:offset={outro_offset:.3f}[vfinal]",
    ]

    fade_out_start = max(0.5, total_final_dur - 1.5)
    has_music = bool(music_path and music_path.is_file())

    if has_music and with_audio:
        final_inputs.extend(
            ["-stream_loop", "-1", "-ss", f"{music_start_sec:.3f}", "-i", str(music_path.resolve())]
        )
        final_fc.append(
            f"[2:a]atrim=0:{total_final_dur:.3f},asetpts=PTS-STARTPTS,"
            f"loudnorm=I=-14:TP=-1.5:LRA=11,"
            f"aresample=48000,aformat=channel_layouts=stereo,"
            f"afade=t=in:st=0:d=0.45,"
            f"afade=t=out:st={fade_out_start:.3f}:d=1.5[amus]"
        )
        final_fc.append(
            f"[0:a]aresample=48000,aformat=channel_layouts=stereo,"
            f"apad=whole_dur={total_final_dur:.3f},atrim=0:{total_final_dur:.3f},asetpts=PTS-STARTPTS,"
            f"afade=t=out:st={max(0.2, outro_offset):.3f}:d=0.5,"
            f"volume={ortam_sesi:.2f}[aamb]"
        )
        final_fc.append("[amus][aamb]amix=inputs=2:duration=first:dropout_transition=2:normalize=0[afinal]")
    elif has_music:
        final_inputs.extend(
            ["-stream_loop", "-1", "-ss", f"{music_start_sec:.3f}", "-i", str(music_path.resolve())]
        )
        final_fc.append(
            f"[2:a]atrim=0:{total_final_dur:.3f},asetpts=PTS-STARTPTS,"
            f"loudnorm=I=-14:TP=-1.5:LRA=11,"
            f"aresample=48000,aformat=channel_layouts=stereo,"
            f"afade=t=in:st=0:d=0.45,"
            f"afade=t=out:st={fade_out_start:.3f}:d=1.5[afinal]"
        )
    elif with_audio:
        final_fc.append(
            f"[0:a]aresample=48000,aformat=channel_layouts=stereo,"
            f"apad=whole_dur={total_final_dur:.3f},atrim=0:{total_final_dur:.3f},asetpts=PTS-STARTPTS,"
            f"afade=t=out:st={max(0.2, outro_offset):.3f}:d=0.5,"
            f"volume={max(0.2, ortam_sesi):.2f}[afinal]"
        )
    else:
        final_inputs.extend(
            ["-f", "lavfi", "-t", f"{total_final_dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
        )
        final_fc.append("[2:a]anull[afinal]")

    cmd_final = [
        ffmpeg_bin,
        "-y",
        *final_inputs,
        "-filter_complex",
        ";".join(final_fc),
        "-map",
        "[vfinal]",
        "-map",
        "[afinal]",
        "-c:v",
        "libx264",
        "-preset",
        encode_preset,
        "-crf",
        str(crf),
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        "-c:a",
        "aac",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-b:a",
        "192k",
        str(output_path.resolve()),
    ]
    subprocess.run(cmd_final, check=True, capture_output=True, **no_window_kwargs())


def swap_music(
    ffmpeg_bin: str,
    video_path: Path,
    music_path: Path,
    output_path: Path,
    total_dur: float,
    music_start_sec: float = 0.0,
) -> None:
    """Replace audio track on an existing video without re-encoding video (-c:v copy)."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fade_out_start = max(0.5, total_dur - 1.5)
    audio_fc = (
        f"[1:a]atrim=0:{total_dur:.3f},asetpts=PTS-STARTPTS,"
        f"loudnorm=I=-14:TP=-1.5:LRA=11,"
        f"aresample=48000,aformat=channel_layouts=stereo,"
        f"afade=t=in:st=0:d=0.45,"
        f"afade=t=out:st={fade_out_start:.3f}:d=1.5[afinal]"
    )
    cmd = [
        ffmpeg_bin,
        "-y",
        "-i",
        str(video_path.resolve()),
        "-stream_loop",
        "-1",
        "-ss",
        f"{music_start_sec:.3f}",
        "-i",
        str(music_path.resolve()),
        "-filter_complex",
        audio_fc,
        "-map",
        "0:v",
        "-map",
        "[afinal]",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        str(output_path.resolve()),
    ]
    subprocess.run(cmd, check=True, capture_output=True, **no_window_kwargs())
