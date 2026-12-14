import json
import os
import shutil
import subprocess
import sys
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps
from pydantic import BaseModel

from motor.beat_sync import analyze_beats, plan_clip_durations
from motor.caption_gen import generate_captions
from motor.compositor import ALL_XFADE_EFFECTS, pick_transition_preset, swap_music
from motor.job_runner import job_runner
from motor.updater import Updater
from motor.utils import find_ffmpeg, find_ffprobe, load_config, no_window_kwargs, probe_video
from motor.worker import compute_auto_duration
from uret import AUDIO_EXTS, IMAGE_EXTS, VIDEO_EXTS, pick_music

if getattr(sys, "frozen", False):
    ROOT_DIR = Path(sys.executable).resolve().parent
    _MEIPASS = Path(getattr(sys, "_MEIPASS", ROOT_DIR))
    FRONTEND_DIST = _MEIPASS / "web" / "frontend" / "dist"
    if not FRONTEND_DIST.is_dir():
        FRONTEND_DIST = ROOT_DIR / "web" / "frontend" / "dist"
else:
    ROOT_DIR = Path(__file__).resolve().parents[2]
    FRONTEND_DIST = ROOT_DIR / "web" / "frontend" / "dist"

GIRDI_DIR = ROOT_DIR / "girdi"
MUZIK_DIR = ROOT_DIR / "muzikler"
CIKTI_DIR = ROOT_DIR / "cikti"
MARKA_DIR = ROOT_DIR / "marka"
CONFIG_PATH = MARKA_DIR / "ayarlar.json"
CATALOG_PATH = MUZIK_DIR / "katalog.json"
PRESETS_PATH = MARKA_DIR / "sablonlar.json"
THUMBS_DIR = ROOT_DIR / ".thumbs"

for d in (GIRDI_DIR, MUZIK_DIR, CIKTI_DIR, MARKA_DIR, THUMBS_DIR):
    d.mkdir(parents=True, exist_ok=True)

updater = Updater(ROOT_DIR)

app = FastAPI(title="Okul Reels Stüdyosu API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory caches to keep live UI typing & thumbnails snappy
_BEAT_CACHE: Dict[Tuple[str, int, float], Tuple[float, List[float], float, float]] = {}
_PROBE_CACHE: Dict[Tuple[str, float], Dict[str, Any]] = {}


def _safe_name(name: str) -> str:
    base = Path(name).name
    if not base or base in (".", "..") or "/" in base or "\\" in base:
        raise HTTPException(status_code=400, detail="Geçersiz dosya adı.")
    return base


def _probe_cached(path: Path) -> Dict[str, Any]:
    mtime = path.stat().st_mtime
    key = (str(path), mtime)
    if key not in _PROBE_CACHE:
        _PROBE_CACHE[key] = probe_video(str(path), find_ffprobe())
    return _PROBE_CACHE[key]


def _beats_cached(path: Path, needed_dur: float) -> Tuple[float, List[float], float, float]:
    bucket = int(round(needed_dur / 5.0) * 5)
    mtime = path.stat().st_mtime
    key = (str(path), bucket, mtime)
    if key not in _BEAT_CACHE:
        _BEAT_CACHE[key] = analyze_beats(str(path), needed_duration=float(max(10, bucket)))
    return _BEAT_CACHE[key]


def _ensure_thumb(src: Path) -> Path:
    thumb_name = f"{src.name}_{int(src.stat().st_mtime)}.jpg"
    thumb_path = THUMBS_DIR / thumb_name
    if thumb_path.is_file():
        return thumb_path

    ext = src.suffix.lower()
    if ext in IMAGE_EXTS:
        with Image.open(src) as img:
            upright = ImageOps.exif_transpose(img).convert("RGB")
            upright.thumbnail((360, 640))
            upright.save(thumb_path, format="JPEG", quality=82)
    else:
        ff = find_ffmpeg()
        subprocess.run(
            [
                ff,
                "-y",
                "-ss",
                "0.3",
                "-i",
                str(src),
                "-frames:v",
                "1",
                "-vf",
                "scale=360:-2",
                str(thumb_path),
            ],
            check=True,
            capture_output=True,
            **no_window_kwargs(),
        )
    return thumb_path


# ---------- Config & Brand ----------


@app.get("/api/config")
def get_config() -> Dict[str, Any]:
    cfg = load_config(str(CONFIG_PATH))
    logo_path = ROOT_DIR / cfg.get("logo_yolu", "marka/logo.png")
    lut_path = ROOT_DIR / cfg.get("lut_yolu", "marka/renk.cube")
    cfg["has_logo"] = logo_path.is_file()
    cfg["has_lut"] = lut_path.is_file()
    cfg["all_xfade_effects"] = ALL_XFADE_EFFECTS
    return cfg


@app.post("/api/config")
def save_config(payload: Dict[str, Any]) -> Dict[str, Any]:
    current = load_config(str(CONFIG_PATH))
    for k in ("has_logo", "has_lut", "all_xfade_effects"):
        payload.pop(k, None)
    current.update(payload)
    CONFIG_PATH.write_text(json.dumps(current, ensure_ascii=False, indent=2), encoding="utf-8")
    return get_config()


@app.get("/api/brand/logo-file")
def get_logo_file():
    cfg = load_config(str(CONFIG_PATH))
    logo_path = ROOT_DIR / cfg.get("logo_yolu", "marka/logo.png")
    if not logo_path.is_file():
        raise HTTPException(status_code=404, detail="Logo bulunamadı.")
    return FileResponse(str(logo_path))


@app.post("/api/brand/logo")
async def upload_logo(file: UploadFile = File(...)) -> Dict[str, Any]:
    dest = MARKA_DIR / "logo.png"
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)
    cfg = load_config(str(CONFIG_PATH))
    cfg["logo_yolu"] = "marka/logo.png"
    CONFIG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"ok": True, "has_logo": True}


@app.post("/api/brand/extract-colors")
def extract_logo_colors() -> Dict[str, str]:
    cfg = load_config(str(CONFIG_PATH))
    logo_path = ROOT_DIR / cfg.get("logo_yolu", "marka/logo.png")
    if not logo_path.is_file():
        raise HTTPException(status_code=404, detail="Önce marka/logo.png yükleyin.")

    with Image.open(logo_path) as img:
        rgba = img.convert("RGBA")
        rgba.thumbnail((256, 256))
        arr = np.array(rgba)
    mask = arr[:, :, 3] > 128
    rgb = arr[mask][:, :3]
    if len(rgb) == 0:
        return {
            "ana_renk": cfg.get("ana_renk", "#D32733"),
            "ikincil_renk": cfg.get("ikincil_renk", "#E3A82B"),
            "arka_plan_renk": cfg.get("arka_plan_renk", "#1A1D22"),
        }

    # Find darkest non-transparent color for background, and most saturated bright colors for primary/accent
    hsv = np.array(Image.fromarray(arr).convert("HSV"))[mask]
    dark_mask = hsv[:, 2] < 65
    if np.any(dark_mask):
        dr, dg, db = np.mean(rgb[dark_mask], axis=0).astype(int)
        bg_hex = f"#{dr:02X}{dg:02X}{db:02X}"
    else:
        bg_hex = "#1A1D22"

    sat_mask = (hsv[:, 1] > 90) & (hsv[:, 2] > 80)
    sat_rgb = rgb[sat_mask] if np.any(sat_mask) else rgb
    q = (sat_rgb // 32) * 32
    vals, counts = np.unique(q, axis=0, return_counts=True)
    order = np.argsort(-counts)
    picked: List[str] = []
    for idx in order:
        bmask = np.all((sat_rgb // 32) == (vals[idx] // 32), axis=1)
        mr, mg, mb = np.mean(sat_rgb[bmask], axis=0).astype(int)
        picked.append(f"#{mr:02X}{mg:02X}{mb:02X}")
        if len(picked) == 2:
            break

    ana = picked[0] if len(picked) >= 1 else "#1D4ED8"
    ikincil = picked[1] if len(picked) >= 2 else "#F59E0B"
    return {"ana_renk": ana, "ikincil_renk": ikincil, "arka_plan_renk": bg_hex}


@app.post("/api/brand/lut")
async def upload_lut(file: UploadFile = File(...)) -> Dict[str, Any]:
    if not file.filename or not file.filename.lower().endswith(".cube"):
        raise HTTPException(status_code=400, detail="Lütfen .cube uzantılı LUT dosyası yükleyin.")
    dest = MARKA_DIR / "renk.cube"
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)
    return {"ok": True, "has_lut": True}


@app.delete("/api/brand/lut")
def delete_lut() -> Dict[str, Any]:
    dest = MARKA_DIR / "renk.cube"
    if dest.is_file():
        dest.unlink()
    return {"ok": True, "has_lut": False}


# ---------- Media (girdi/) ----------


@app.get("/api/media")
def list_media() -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    for p in sorted(GIRDI_DIR.iterdir()):
        if not p.is_file():
            continue
        ext = p.suffix.lower()
        if ext not in (VIDEO_EXTS | IMAGE_EXTS):
            continue
        stat = p.stat()
        has_thumb = True

        if ext in IMAGE_EXTS:
            with Image.open(p) as img:
                upright = ImageOps.exif_transpose(img)
                w, h = upright.size
            dur = 0.0
            mtype = "photo"
        else:
            try:
                info = _probe_cached(p)
                w, h, dur = info["width"], info["height"], round(info["duration"], 2)
            except Exception:
                w, h, dur = 0, 0, 0.0
            mtype = "video"

        items.append(
            {
                "filename": p.name,
                "type": mtype,
                "size_mb": round(stat.st_size / (1024 * 1024), 2),
                "width": w,
                "height": h,
                "duration": dur,
                "thumb_url": f"/api/media/thumb/{p.name}?v={int(stat.st_mtime)}" if has_thumb else "",
                "file_url": f"/api/media/file/{p.name}",
            }
        )
    return items


@app.post("/api/media/upload")
async def upload_media(files: List[UploadFile] = File(...)) -> Dict[str, Any]:
    saved = []
    for up in files:
        if not up.filename:
            continue
        name = _safe_name(up.filename)
        if Path(name).suffix.lower() not in (VIDEO_EXTS | IMAGE_EXTS):
            continue
        dest = GIRDI_DIR / name
        with dest.open("wb") as f:
            shutil.copyfileobj(up.file, f)
        saved.append(name)
    return {"saved": saved}


@app.delete("/api/media/{filename}")
def delete_media(filename: str) -> Dict[str, Any]:
    name = _safe_name(filename)
    p = GIRDI_DIR / name
    if not p.is_file():
        raise HTTPException(status_code=404, detail="Medya bulunamadı.")
    p.unlink()
    return {"ok": True}


@app.get("/api/media/thumb/{filename}")
def get_media_thumb(filename: str):
    name = _safe_name(filename)
    p = GIRDI_DIR / name
    if not p.is_file():
        raise HTTPException(status_code=404, detail="Medya bulunamadı.")
    thumb = _ensure_thumb(p)
    return FileResponse(str(thumb), media_type="image/jpeg")


@app.get("/api/media/file/{filename}")
def get_media_file(filename: str):
    name = _safe_name(filename)
    p = GIRDI_DIR / name
    if not p.is_file():
        raise HTTPException(status_code=404, detail="Medya bulunamadı.")
    return FileResponse(str(p))


# ---------- Music (muzikler/) ----------


def _load_catalog() -> List[Dict[str, Any]]:
    if not CATALOG_PATH.is_file():
        return []
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def _save_catalog(data: List[Dict[str, Any]]) -> None:
    CATALOG_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


@app.get("/api/music")
def list_music() -> List[Dict[str, Any]]:
    catalog = _load_catalog()
    by_name = {c.get("dosya"): c for c in catalog}
    result: List[Dict[str, Any]] = []

    for c in catalog:
        p = MUZIK_DIR / c.get("dosya", "")
        if p.is_file():
            result.append({**c, "file_url": f"/api/music/file/{p.name}"})

    for p in sorted(MUZIK_DIR.iterdir()):
        if p.is_file() and p.suffix.lower() in AUDIO_EXTS and p.name not in by_name:
            result.append(
                {
                    "dosya": p.name,
                    "tema": "genel",
                    "bpm": 120.0,
                    "sure": 0.0,
                    "aciklama": p.stem,
                    "anahtar_kelimeler": [],
                    "file_url": f"/api/music/file/{p.name}",
                }
            )
    return result


@app.get("/api/music/file/{filename}")
def get_music_file(filename: str):
    name = _safe_name(filename)
    p = MUZIK_DIR / name
    if not p.is_file():
        raise HTTPException(status_code=404, detail="Müzik bulunamadı.")
    return FileResponse(str(p))


@app.post("/api/music/upload")
async def upload_music(
    file: UploadFile = File(...),
    tema: str = Form("genel"),
    aciklama: str = Form(""),
    anahtar_kelimeler: str = Form(""),
) -> Dict[str, Any]:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Dosya seçilmedi.")
    name = _safe_name(file.filename)
    if Path(name).suffix.lower() not in AUDIO_EXTS:
        raise HTTPException(status_code=400, detail="Desteklenmeyen ses formatı.")
    dest = MUZIK_DIR / name
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    bpm, _, dur, _ = _beats_cached(dest, 30.0)
    kws = [k.strip() for k in anahtar_kelimeler.split(",") if k.strip()]
    catalog = [c for c in _load_catalog() if c.get("dosya") != name]
    entry = {
        "dosya": name,
        "tema": tema.strip() or "genel",
        "bpm": round(bpm, 1),
        "sure": round(dur, 1),
        "aciklama": aciklama.strip() or Path(name).stem,
        "anahtar_kelimeler": kws,
    }
    catalog.append(entry)
    _save_catalog(catalog)
    return {**entry, "file_url": f"/api/music/file/{name}"}


class MusicUpdate(BaseModel):
    tema: str
    aciklama: str
    anahtar_kelimeler: List[str]


@app.put("/api/music/{filename}")
def update_music_meta(filename: str, body: MusicUpdate) -> Dict[str, Any]:
    name = _safe_name(filename)
    catalog = _load_catalog()
    updated = None
    for c in catalog:
        if c.get("dosya") == name:
            c["tema"] = body.tema
            c["aciklama"] = body.aciklama
            c["anahtar_kelimeler"] = body.anahtar_kelimeler
            updated = c
            break
    if updated is None:
        updated = {
            "dosya": name,
            "tema": body.tema,
            "bpm": 120.0,
            "sure": 0.0,
            "aciklama": body.aciklama,
            "anahtar_kelimeler": body.anahtar_kelimeler,
        }
        catalog.append(updated)
    _save_catalog(catalog)
    return updated


@app.delete("/api/music/{filename}")
def delete_music(filename: str) -> Dict[str, Any]:
    name = _safe_name(filename)
    p = MUZIK_DIR / name
    if p.is_file():
        p.unlink()
    catalog = [c for c in _load_catalog() if c.get("dosya") != name]
    _save_catalog(catalog)
    return {"ok": True}


# ---------- Autonomous Plan & Live Simulation ----------


@app.post("/api/plan-preview")
def plan_preview(payload: Dict[str, Any]) -> Dict[str, Any]:
    cfg = load_config(str(CONFIG_PATH))
    baslik = (payload.get("baslik") or "").strip()
    alt_baslik = (payload.get("alt_baslik") or "").strip()
    konu = (payload.get("konu") or "").strip()
    topic_query = f"{baslik} {alt_baslik} {konu}".strip()

    items = payload.get("media_items") or []
    num_items = len(items)
    auto_dur = compute_auto_duration(num_items)

    sure_raw = payload.get("sure")
    target_dur = auto_dur if (sure_raw is None or sure_raw == "auto") else float(sure_raw)

    gecis_paketi = payload.get("gecis_paketi") or cfg.get("varsayilan_gecis", "otomatik")
    preset_name, transition_list, preset_dur = pick_transition_preset(gecis_paketi, topic_query)
    ozel_gecisler = payload.get("ozel_gecisler")
    if isinstance(ozel_gecisler, list) and len(ozel_gecisler) > 0:
        transition_list = ozel_gecisler
    gecis_suresi = float(payload.get("gecis_suresi") or preset_dur)

    muzik_modu = payload.get("muzik_modu", "otomatik")
    muzik_dosya = payload.get("muzik_dosya")
    music_info: Dict[str, Any] = {
        "music_file": None,
        "music_reason": "müziksiz",
        "music_desc": "Müziksiz",
        "music_bpm": 0.0,
        "music_duration": 0.0,
        "music_start_sec": 0.0,
        "music_url": None,
    }
    beat_times: Optional[List[float]] = None

    if muzik_modu != "muziksiz":
        explicit = str(MUZIK_DIR / muzik_dosya) if (muzik_modu == "secili" and muzik_dosya) else None
        mpath, mreason = pick_music(explicit, topic_query)
        if mpath and mpath.is_file():
            bpm, beats, mdur, auto_start = _beats_cached(mpath, target_dur + 3.0)
            manual_start = payload.get("muzik_baslangic")
            if manual_start is not None and manual_start != "" and manual_start != "auto":
                start_sec = max(0.0, min(max(0.0, mdur - 3.0), float(manual_start)))
                beat_times = None
            else:
                start_sec = auto_start
                beat_times = beats

            catalog = _load_catalog()
            meta = next((c for c in catalog if c.get("dosya") == mpath.name), {})
            music_info = {
                "music_file": mpath.name,
                "music_reason": mreason,
                "music_desc": meta.get("aciklama") or mpath.stem,
                "music_bpm": round(bpm, 1),
                "music_duration": round(mdur, 1),
                "music_start_sec": round(start_sec, 1),
                "music_url": f"/api/music/file/{mpath.name}",
            }

    durations = plan_clip_durations(
        num_clips=num_items,
        target_duration=target_dur,
        beat_times=beat_times,
        transition_dur=gecis_suresi,
    )

    timeline = []
    cursor = 0.0
    for idx, (it, auto_seg_dur) in enumerate(zip(items, durations)):
        seg_dur = float(it["duration"]) if it.get("duration") else auto_seg_dur
        visible_dur = max(0.8, seg_dur - (gecis_suresi if idx < num_items - 1 else 0.0))
        fname = it["filename"]
        is_photo = Path(fname).suffix.lower() in IMAGE_EXTS
        timeline.append(
            {
                "filename": fname,
                "type": "photo" if is_photo else "video",
                "start_at": round(cursor, 2),
                "duration": round(visible_dur, 2),
                "transition": transition_list[idx % len(transition_list)] if idx < num_items - 1 else "fade",
                "thumb_url": f"/api/media/thumb/{fname}",
                "file_url": f"/api/media/file/{fname}",
            }
        )
        cursor += visible_dur

    return {
        "auto_duration": auto_dur,
        "target_duration": round(cursor if timeline else target_dur, 1),
        "outro_duration": 3.0,
        "total_with_outro": round((cursor if timeline else target_dur) + 3.0, 1),
        "preset_name": preset_name,
        "transition_list": transition_list,
        "transition_dur": gecis_suresi,
        **music_info,
        "timeline": timeline,
    }


# ---------- Render & Jobs ----------


@app.post("/api/render")
def start_render(payload: Dict[str, Any]) -> Dict[str, Any]:
    return job_runner.start_job(payload)


@app.get("/api/jobs/{job_id}")
def get_job_status(job_id: str) -> Dict[str, Any]:
    job = job_runner.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="İş bulunamadı.")
    return job


@app.post("/api/jobs/{job_id}/cancel")
def cancel_job(job_id: str) -> Dict[str, Any]:
    ok = job_runner.cancel_job(job_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Aktif iş bulunamadı.")
    return {"ok": True}


# ---------- GitHub Auto-Update ----------


@app.get("/api/update/status")
def get_update_status() -> Dict[str, Any]:
    return updater.check_github()


class UpdateConfigRequest(BaseModel):
    github_repo: str


@app.post("/api/update/config")
def set_update_config(req: UpdateConfigRequest) -> Dict[str, Any]:
    updater.save_repo(req.github_repo)
    return updater.check_github()


class UpdateInstallRequest(BaseModel):
    download_url: str


@app.post("/api/update/install")
def install_update(req: UpdateInstallRequest) -> Dict[str, Any]:
    return updater.start_download_and_install(req.download_url)


@app.get("/api/update/download-status")
def get_update_download_status() -> Dict[str, Any]:
    return updater.get_download_state()


# ---------- Outputs (cikti/) & Fast Swap ----------


@app.get("/api/outputs")
def list_outputs() -> List[Dict[str, Any]]:
    files = sorted(
        [p for p in CIKTI_DIR.iterdir() if p.is_file() and p.suffix.lower() == ".mp4"],
        key=lambda x: x.stat().st_mtime,
        reverse=True,
    )
    items = []
    for p in files:
        st = p.stat()
        try:
            info = _probe_cached(p)
            dur = round(info["duration"], 1)
            res = f"{info['width']}x{info['height']}"
        except Exception:
            dur = 0.0
            res = "1080x1920"
        items.append(
            {
                "filename": p.name,
                "size_mb": round(st.st_size / (1024 * 1024), 2),
                "duration": dur,
                "resolution": res,
                "modified_ts": st.st_mtime,
                "url": f"/api/outputs/file/{p.name}",
            }
        )
    return items


@app.get("/api/outputs/file/{filename}")
def get_output_file(filename: str):
    name = _safe_name(filename)
    p = CIKTI_DIR / name
    if not p.is_file():
        raise HTTPException(status_code=404, detail="Çıktı dosyası bulunamadı.")
    return FileResponse(str(p), media_type="video/mp4")


@app.delete("/api/outputs/{filename}")
def delete_output_file(filename: str) -> Dict[str, Any]:
    name = _safe_name(filename)
    p = CIKTI_DIR / name
    if not p.is_file():
        raise HTTPException(status_code=404, detail="Dosya bulunamadı.")
    p.unlink()
    return {"ok": True}


@app.post("/api/outputs/open-folder")
def open_outputs_folder() -> Dict[str, Any]:
    if os.name == "nt":
        subprocess.Popen(["explorer.exe", str(CIKTI_DIR.resolve())])
    return {"ok": True}


class SwapMusicRequest(BaseModel):
    video_filename: str
    music_filename: str
    music_start_sec: Optional[float] = None
    output_filename: Optional[str] = None


@app.post("/api/outputs/swap-music")
def fast_swap_music(req: SwapMusicRequest) -> Dict[str, Any]:
    vname = _safe_name(req.video_filename)
    mname = _safe_name(req.music_filename)
    vpath = CIKTI_DIR / vname
    mpath = MUZIK_DIR / mname
    if not vpath.is_file() or not mpath.is_file():
        raise HTTPException(status_code=404, detail="Video veya müzik bulunamadı.")

    vinfo = _probe_cached(vpath)
    total_dur = float(vinfo["duration"])
    bpm, _, mdur, auto_start = _beats_cached(mpath, total_dur)
    start_sec = (
        max(0.0, min(max(0.0, mdur - 3.0), float(req.music_start_sec)))
        if req.music_start_sec is not None
        else auto_start
    )

    out_name = _safe_name(req.output_filename) if req.output_filename else f"{vpath.stem}_{mpath.stem[:14]}.mp4"
    out_path = CIKTI_DIR / out_name
    swap_music(find_ffmpeg(), vpath, mpath, out_path, total_dur, start_sec)
    return {
        "ok": True,
        "filename": out_path.name,
        "url": f"/api/outputs/file/{out_path.name}",
        "bpm": round(bpm, 1),
        "music_start_sec": round(start_sec, 1),
    }


# ---------- Presets & Captions ----------


@app.get("/api/presets")
def list_presets() -> List[Dict[str, Any]]:
    if not PRESETS_PATH.is_file():
        return []
    return json.loads(PRESETS_PATH.read_text(encoding="utf-8"))


@app.post("/api/presets")
def save_preset(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    presets = list_presets()
    pid = payload.get("id") or uuid.uuid4().hex[:8]
    entry = {**payload, "id": pid}
    presets = [p for p in presets if p.get("id") != pid]
    presets.insert(0, entry)
    PRESETS_PATH.write_text(json.dumps(presets, ensure_ascii=False, indent=2), encoding="utf-8")
    return presets


@app.delete("/api/presets/{preset_id}")
def delete_preset(preset_id: str) -> List[Dict[str, Any]]:
    presets = [p for p in list_presets() if p.get("id") != preset_id]
    PRESETS_PATH.write_text(json.dumps(presets, ensure_ascii=False, indent=2), encoding="utf-8")
    return presets


class CaptionRequest(BaseModel):
    baslik: str
    alt_baslik: str = ""
    konu: str = ""


@app.post("/api/caption")
def create_caption(req: CaptionRequest) -> Dict[str, Any]:
    cfg = load_config(str(CONFIG_PATH))
    return generate_captions(req.baslik, req.alt_baslik, req.konu, cfg)


# ---------- Static React SPA ----------

if (FRONTEND_DIST / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="assets")


@app.get("/{full_path:path}")
def serve_spa(full_path: str):
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="API endpoint bulunamadı.")
    index_file = FRONTEND_DIST / "index.html"
    if index_file.is_file():
        return FileResponse(str(index_file))
    return HTMLResponse(
        "<h2>Okul Reels Stüdyosu</h2><p>Frontend henüz derlenmedi (`web/frontend`).</p>",
        status_code=200,
    )
