import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, Optional


def no_window_kwargs() -> Dict[str, Any]:
    """Suppress flashing console windows when spawning CLI tools from pythonw/frozen GUI."""
    if os.name == "nt":
        return {"creationflags": subprocess.CREATE_NO_WINDOW}
    return {}


def _find_binary(name: str) -> str:
    """Locate ffmpeg.exe or ffprobe.exe in bundled bin/, PATH, or WinGet locations."""
    exe_name = f"{name}.exe" if os.name == "nt" and not name.endswith(".exe") else name

    # Check bundled bin/ next to executable or project root first
    bundled_candidates = [
        Path(sys.executable).resolve().parent / "bin" / exe_name,
        Path(__file__).resolve().parents[1] / "bin" / exe_name,
    ]
    for cand in bundled_candidates:
        if cand.is_file():
            return str(cand)

    found = shutil.which(name)
    if found:
        return found

    local_app = os.environ.get("LOCALAPPDATA", "")
    search_roots = []
    if local_app:
        winget_dir = Path(local_app) / "Microsoft" / "WinGet" / "Packages"
        if winget_dir.exists():
            search_roots.extend(winget_dir.glob("Gyan.FFmpeg*"))
    search_roots.append(Path("C:/ffmpeg/bin"))
    search_roots.append(Path("C:/Program Files/ffmpeg/bin"))

    for root in search_roots:
        if not root.exists():
            continue
        direct = root / exe_name
        if direct.is_file():
            return str(direct)
        for match in root.rglob(exe_name):
            if match.is_file():
                return str(match)

    raise FileNotFoundError(
        f"{name} bulunamadı. Lütfen FFmpeg'in kurulu olduğundan emin olun."
    )


def find_ffmpeg() -> str:
    return _find_binary("ffmpeg")


def find_ffprobe() -> str:
    return _find_binary("ffprobe")


def load_config(path: str = "marka/ayarlar.json") -> Dict[str, Any]:
    cfg_path = Path(path)
    if not cfg_path.exists():
        raise FileNotFoundError(f"Ayar dosyası bulunamadı: {cfg_path}")
    with cfg_path.open("r", encoding="utf-8") as f:
        return json.load(f)


def probe_video(path: str, ffprobe_bin: Optional[str] = None) -> Dict[str, Any]:
    ffprobe = ffprobe_bin or find_ffprobe()
    cmd = [
        ffprobe,
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True, **no_window_kwargs())
    data = json.loads(res.stdout)

    video_stream = next(
        (s for s in data.get("streams", []) if s.get("codec_type") == "video"),
        None,
    )
    if not video_stream:
        raise ValueError(f"Video akışı bulunamadı: {path}")

    has_audio = any(
        s.get("codec_type") == "audio" for s in data.get("streams", [])
    )

    width = int(video_stream.get("width", 0))
    height = int(video_stream.get("height", 0))

    # Handle rotation metadata if present
    rotation = 0
    for side in video_stream.get("side_data_list", []):
        if "rotation" in side:
            rotation = int(abs(float(side["rotation"])))
    tags = video_stream.get("tags", {})
    if "rotate" in tags:
        rotation = int(abs(float(tags["rotate"])))
    if rotation in (90, 270):
        width, height = height, width

    duration = float(
        video_stream.get("duration")
        or data.get("format", {}).get("duration")
        or 0.0
    )

    fps_str = video_stream.get("r_frame_rate", "30/1")
    try:
        num, den = fps_str.split("/")
        fps = float(num) / float(den) if float(den) != 0 else 30.0
    except Exception:
        fps = 30.0

    return {
        "width": width,
        "height": height,
        "duration": duration,
        "fps": fps,
        "has_audio": has_audio,
    }


def slugify(text: str) -> str:
    tr_map = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    cleaned = text.translate(tr_map).lower()
    cleaned = re.sub(r"[^a-z0-9]+", "_", cleaned)
    return cleaned.strip("_") or "okul_reels"
