import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, Tuple

from PIL import Image, ImageDraw, ImageFont


def render_remotion_assets(
    config: Dict[str, Any],
    title: str,
    subtitle: str,
    work_dir: Path,
    remotion_dir: Path = Path("remotion"),
) -> Tuple[Path, Path]:
    """Render TitleOverlay (.mov with alpha) and OutroCard (.mp4) using Remotion."""
    public_dir = remotion_dir / "public"
    public_dir.mkdir(parents=True, exist_ok=True)
    dest_logo = public_dir / "logo.png"

    logo_path = Path(config.get("logo_yolu", "marka/logo.png"))
    has_logo = logo_path.is_file()
    if has_logo:
        shutil.copy2(logo_path, dest_logo)
    elif dest_logo.exists():
        dest_logo.unlink()

    props = {
        "baslik": title,
        "alt_baslik": subtitle or "",
        "okul_adi": config.get("okul_adi", "Okul"),
        "instagram": config.get("instagram", ""),
        "slogan": config.get("slogan", ""),
        "ana_renk": config.get("ana_renk", "#1D4ED8"),
        "ikincil_renk": config.get("ikincil_renk", "#F59E0B"),
        "arka_plan_renk": config.get("arka_plan_renk", "#0F172A"),
        "yazi_rengi": config.get("yazi_rengi", "#FFFFFF"),
        "hasLogo": has_logo,
    }

    props_file = work_dir / "remotion_props.json"
    props_file.write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")

    title_out = (work_dir / "title_overlay.mov").resolve()
    outro_out = (work_dir / "outro.mp4").resolve()
    npx_cmd = "npx.cmd" if os.name == "nt" else "npx"

    cmd_title = [
        npx_cmd,
        "remotion",
        "render",
        "src/index.ts",
        "TitleOverlay",
        str(title_out),
        "--codec=prores",
        "--prores-profile=4444",
        "--image-format=png",
        "--pixel-format=yuva444p10le",
        f"--props={props_file.resolve()}",
        "--log=error",
    ]
    subprocess.run(cmd_title, cwd=str(remotion_dir.resolve()), check=True)

    cmd_outro = [
        npx_cmd,
        "remotion",
        "render",
        "src/index.ts",
        "OutroCard",
        str(outro_out),
        "--codec=h264",
        "--pixel-format=yuv420p",
        f"--props={props_file.resolve()}",
        "--log=error",
    ]
    subprocess.run(cmd_outro, cwd=str(remotion_dir.resolve()), check=True)

    return title_out, outro_out


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
    )
    for path in candidates:
        if Path(path).is_file():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def render_pillow_fallback(
    config: Dict[str, Any],
    title: str,
    subtitle: str,
    work_dir: Path,
    ffmpeg_bin: str,
) -> Tuple[Path, Path]:
    """Fast CPU-only Pillow fallback for title overlay PNG and outro MP4."""
    w = int(config.get("genislik", 1080))
    h = int(config.get("yukseklik", 1920))
    ana = config.get("ana_renk", "#1D4ED8")
    ikincil = config.get("ikincil_renk", "#F59E0B")
    arka = config.get("arka_plan_renk", "#0F172A")
    yazi = config.get("yazi_rengi", "#FFFFFF")
    okul = config.get("okul_adi", "Okul")
    insta = config.get("instagram", "")

    # 1. Transparent Title PNG
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    card_box = [72, 280, w - 72, 560]
    draw.rounded_rectangle(card_box, radius=32, fill=(15, 23, 42, 200), outline=(255, 255, 255, 65), width=2)

    font_sub = _load_font(28, bold=True)
    font_title = _load_font(54, bold=True)
    pill_text = (subtitle or okul).upper()
    draw.rounded_rectangle([110, 315, 110 + min(700, len(pill_text) * 20 + 50), 372], radius=28, fill=ana)
    draw.text((135, 327), pill_text, font=font_sub, fill=yazi)
    draw.text((110, 398), title[:34], font=font_title, fill=yazi)
    draw.rounded_rectangle([110, 490, 290, 498], radius=4, fill=ikincil)

    title_png = (work_dir / "title_overlay.png").resolve()
    img.save(title_png)

    # 2. Outro PNG -> MP4
    outro_img = Image.new("RGB", (w, h), arka)
    odraw = ImageDraw.Draw(outro_img)
    font_big = _load_font(62, bold=True)
    font_sm = _load_font(36, bold=False)
    odraw.text((w // 2, h // 2 - 40), okul, font=font_big, fill=yazi, anchor="mm")
    if insta:
        odraw.text((w // 2, h // 2 + 60), insta, font=font_sm, fill=ikincil, anchor="mm")

    outro_png = (work_dir / "outro.png").resolve()
    outro_img.save(outro_png)

    outro_mp4 = (work_dir / "outro.mp4").resolve()
    subprocess.run(
        [
            ffmpeg_bin,
            "-y",
            "-loop",
            "1",
            "-i",
            str(outro_png),
            "-t",
            "3.0",
            "-vf",
            "fps=30,format=yuv420p",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(outro_mp4),
        ],
        check=True,
        capture_output=True,
    )
    return title_png, outro_mp4
