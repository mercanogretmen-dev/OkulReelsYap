import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, Tuple

from PIL import Image, ImageDraw, ImageFont

from motor.utils import no_window_kwargs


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
    subprocess.run(cmd_title, cwd=str(remotion_dir.resolve()), check=True, **no_window_kwargs())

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
    subprocess.run(cmd_outro, cwd=str(remotion_dir.resolve()), check=True, **no_window_kwargs())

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


def _wrap_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    max_width: int,
    max_lines: int = 2,
) -> list[str]:
    words = text.strip().split()
    if not words:
        return []
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        if draw.textlength(candidate, font=font) <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
            if len(lines) >= max_lines:
                break
    if len(lines) < max_lines and current:
        lines.append(current)
    elif len(lines) == max_lines and words:
        # Trim last line cleanly with ellipsis only if words overflowed
        used = sum(len(line.split()) for line in lines)
        if used < len(words):
            last = lines[-1]
            while len(last) > 3 and draw.textlength(last + "...", font=font) > max_width:
                last = last[:-1].rstrip()
            lines[-1] = last + "..."
    return lines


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
    fps = int(config.get("fps", 30))
    ana = config.get("ana_renk", "#1D4ED8")
    ikincil = config.get("ikincil_renk", "#F59E0B")
    arka = config.get("arka_plan_renk", "#0F172A")
    yazi = config.get("yazi_rengi", "#FFFFFF")
    okul = config.get("okul_adi", "Okul")
    insta = config.get("instagram", "")
    slogan = config.get("slogan", "")
    logo_path = Path(config.get("logo_yolu", "marka/logo.png"))

    # 1. Transparent Title PNG (word-wrapped, dynamically sized card)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    font_sub = _load_font(28, bold=True)
    font_title = _load_font(54, bold=True)
    pad_x = 110
    max_text_w = w - 2 * pad_x

    pill_text = (subtitle or okul).strip().upper()
    pill_w = min(max_text_w, max(160, int(draw.textlength(pill_text, font=font_sub)) + 56))
    title_lines = _wrap_text(draw, title, font_title, max_text_w, max_lines=2) or [okul]
    line_h = 68
    card_top = 280
    card_bottom = 415 + len(title_lines) * line_h + 44

    draw.rounded_rectangle(
        [72, card_top, w - 72, card_bottom],
        radius=32,
        fill=(15, 23, 42, 212),
        outline=(255, 255, 255, 75),
        width=2,
    )
    draw.rounded_rectangle([pad_x, card_top + 36, pad_x + pill_w, card_top + 92], radius=28, fill=ana)
    draw.text((pad_x + 28, card_top + 48), pill_text, font=font_sub, fill=yazi)

    y_cur = card_top + 114
    for line in title_lines:
        draw.text((pad_x, y_cur), line, font=font_title, fill=yazi)
        y_cur += line_h

    draw.rounded_rectangle([pad_x, y_cur + 12, pad_x + 190, y_cur + 20], radius=4, fill=ikincil)

    title_png = (work_dir / "title_overlay.png").resolve()
    img.save(title_png)

    # 2. Outro PNG -> MP4 (logo + school name + slogan + Instagram badge)
    outro_img = Image.new("RGB", (w, h), arka)
    odraw = ImageDraw.Draw(outro_img)
    odraw.rounded_rectangle([64, 140, w - 64, h - 140], radius=44, outline=ana, width=3)

    center_x = w // 2
    y_cursor = h // 2 - 220

    if logo_path.is_file():
        with Image.open(logo_path) as raw_logo:
            logo = raw_logo.convert("RGBA")
            logo.thumbnail((250, 250), Image.Resampling.LANCZOS)
            lx = center_x - logo.width // 2
            ly = y_cursor - logo.height // 2
            outro_img.paste(logo, (lx, ly), logo)
            y_cursor = ly + logo.height + 68
    else:
        y_cursor = h // 2 - 90

    font_big = _load_font(58, bold=True)
    font_slogan = _load_font(34, bold=False)
    font_insta = _load_font(36, bold=True)

    okul_lines = _wrap_text(odraw, okul, font_big, w - 180, max_lines=2) or [okul]
    for line in okul_lines:
        odraw.text((center_x, y_cursor), line, font=font_big, fill=yazi, anchor="mm")
        y_cursor += 72

    odraw.rounded_rectangle([center_x - 100, y_cursor - 12, center_x + 100, y_cursor - 4], radius=4, fill=ikincil)
    y_cursor += 42

    if slogan:
        slogan_lines = _wrap_text(odraw, slogan, font_slogan, w - 200, max_lines=2)
        for sline in slogan_lines:
            odraw.text((center_x, y_cursor), sline, font=font_slogan, fill="#E2E8F0", anchor="mm")
            y_cursor += 48
        y_cursor += 26

    if insta:
        badge_w = min(w - 200, max(260, int(odraw.textlength(insta, font=font_insta)) + 84))
        badge_box = [center_x - badge_w // 2, y_cursor - 28, center_x + badge_w // 2, y_cursor + 36]
        odraw.rounded_rectangle(badge_box, radius=32, fill=ana, outline=ikincil, width=2)
        odraw.text((center_x, y_cursor + 4), insta, font=font_insta, fill=yazi, anchor="mm")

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
            f"fps={fps},format=yuv420p",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(outro_mp4),
        ],
        check=True,
        capture_output=True,
        **no_window_kwargs(),
    )
    return title_png, outro_mp4
