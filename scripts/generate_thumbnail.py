#!/usr/bin/env python3
"""YaxStudio Automated Cover Thumbnail Generator (Viral Story Hook & Visual Director).

Supports 4 adaptive visual modes defined in config/thumbnail_persona.json:
  - editorial   (9:16 Style A: Editorial Sans + Amber Pill #F4B852)
  - storybook   (9:16 Style B: Warm Storybook / Kawaii Diary, soft cream scrim + pastel pill)
  - cinema_16_9   (16:9 Style C: High-contrast atmospheric side-scrim for YouTube long-form)
  - netflix       (9:16 or 16:9 Style D: Netflix Key-Art Poster, zero pill box, cinematic serif + crimson accent bar)
  - youtube_viral (16:9 or 9:16 Style E: Clean High-CTR YouTube Viral, pop contrast + bold white/yellow stroke + tilted highlight)

Usage:
  python scripts/generate_thumbnail.py ^
    --image assets/images/shot_12.jpg ^
    --out output/thumbnail_9x16.png ^
    --storyboard storyboard.json ^
    --mode auto ^
    --layout top ^
    --eyebrow "DIARY · KALAMANA BERCERITA" ^
    --line1 "DOA KAMI" ^
    --line2 "SEBELUM TIDUR:" ^
    --highlight "PULANGKAN IBU."
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

SKILL_ROOT = Path(__file__).resolve().parent.parent
PERSONA_PATH = SKILL_ROOT / "config" / "thumbnail_persona.json"

STORYBOOK_KEYWORDS = ("kawaii", "doodle", "storybook", "crayon", "papercraft", "pastel", "sketchbook")


def _resolve_font(candidates: list[Path]) -> Path:
    for p in candidates:
        if p.exists():
            return p
    raise FileNotFoundError(f"No usable font found in: {candidates}")


FONT_EDITORIAL_BOLD = _resolve_font([
    Path(r"d:\ANTIGRAVITY\STORY\projects\akun-kedua\assets\fonts\PlusJakartaSans-ExtraBold.ttf"),
    Path(r"C:\Windows\Fonts\segoeuib.ttf"),
    Path(r"C:\Windows\Fonts\arialbd.ttf"),
])
FONT_STORYBOOK_BOLD = _resolve_font([
    Path(r"C:\Windows\Fonts\trebucbd.ttf"),
    Path(r"d:\ANTIGRAVITY\STORY\projects\akun-kedua\assets\fonts\PlusJakartaSans-ExtraBold.ttf"),
    Path(r"C:\Windows\Fonts\segoeuib.ttf"),
])
FONT_CINEMA_BOLD = _resolve_font([
    Path(r"d:\ANTIGRAVITY\STORY\projects\akun-kedua\assets\fonts\PlusJakartaSans-ExtraBold.ttf"),
    Path(r"C:\Windows\Fonts\georgiab.ttf"),
    Path(r"C:\Windows\Fonts\arialbd.ttf"),
])
FONT_NETFLIX_SERIF = _resolve_font([
    Path(r"C:\Windows\Fonts\georgiab.ttf"),
    Path(r"C:\Windows\Fonts\cambriab.ttf"),
    Path(r"d:\ANTIGRAVITY\STORY\projects\akun-kedua\assets\fonts\PlusJakartaSans-ExtraBold.ttf"),
])
FONT_VIRAL_BOLD = _resolve_font([
    Path(r"C:\Windows\Fonts\Swis721 Blk BT Black.ttf"),
    Path(r"C:\Windows\Fonts\impact.ttf"),
    Path(r"d:\ANTIGRAVITY\STORY\projects\akun-kedua\assets\fonts\PlusJakartaSans-ExtraBold.ttf"),
    Path(r"C:\Windows\Fonts\arialbd.ttf"),
])
FONT_SEMI = _resolve_font([
    Path(r"d:\ANTIGRAVITY\STORY\projects\akun-kedua\assets\fonts\PlusJakartaSans-Bold.ttf"),
    Path(r"C:\Windows\Fonts\segoeuib.ttf"),
    Path(r"C:\Windows\Fonts\arialbd.ttf"),
])
FONT_MONO = _resolve_font([
    Path(r"d:\ANTIGRAVITY\STORY\projects\akun-kedua\assets\fonts\JetBrainsMono-Medium.ttf"),
    Path(r"C:\Windows\Fonts\consola.ttf"),
    Path(r"C:\Windows\Fonts\segoeui.ttf"),
])


def _load_persona() -> dict:
    if PERSONA_PATH.exists():
        try:
            return json.loads(PERSONA_PATH.read_text(encoding="utf-8-sig"))
        except Exception:
            pass
    return {}


def resolve_mode_and_ratio(
    requested_mode: str,
    requested_ratio: str,
    storyboard_path: Path | None,
) -> tuple[str, str]:
    story = {}
    if storyboard_path and storyboard_path.exists():
        try:
            story = json.loads(storyboard_path.read_text(encoding="utf-8-sig"))
        except Exception:
            story = {}

    platform = str(story.get("platform", "")).lower()
    visual_style = str(story.get("visual_style", "")).lower()
    custom_desc = str(story.get("custom_visual_style", "")).lower()
    story_thumb_mode = str(story.get("thumbnail_mode", "")).strip().lower()

    ratio = requested_ratio
    if ratio == "auto":
        ratio = "16:9" if platform in ("youtube_16_9", "cinema_21_9") or requested_mode == "cinema_16_9" or story_thumb_mode == "cinema_16_9" else "9:16"

    mode = requested_mode
    if mode == "auto" and story_thumb_mode in ("editorial", "storybook", "cinema_16_9", "netflix", "youtube_viral"):
        mode = story_thumb_mode
    if mode == "auto":
        if ratio == "16:9":
            mode = "cinema_16_9"
        elif visual_style in (
            "kawaii_ink_doodle",
            "whimsical_crayon_storybook",
            "pastel_papercraft_diorama",
            "minimalist_sketch_explainer",
        ) or (visual_style == "custom" and any(k in custom_desc for k in STORYBOOK_KEYWORDS)):
            mode = "storybook"
        else:
            mode = "editorial"

    return mode, ratio


def _measure(text: str, font: ImageFont.FreeTypeFont) -> tuple[int, int, int, int]:
    return ImageDraw.Draw(Image.new("RGBA", (10, 10))).textbbox((0, 0), text, font=font)


def _fit_font(font_path: Path, text: str, max_width: int, start_size: int, min_size: int = 40) -> ImageFont.FreeTypeFont:
    size = start_size
    while size >= min_size:
        f = ImageFont.truetype(str(font_path), size)
        b = _measure(text, f)
        if (b[2] - b[0]) <= max_width:
            return f
        size -= 2
    return ImageFont.truetype(str(font_path), min_size)


def _parse_hex_rgb(hex_str: str) -> tuple[int, int, int]:
    h = hex_str.strip().lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _prepare_canvas(
    img_path: Path,
    target_w: int,
    target_h: int,
    mode: str,
    layout: str,
    side: str,
    shift_y_ratio: float,
    mode_cfg: dict,
) -> Image.Image:
    im = Image.open(img_path).convert("RGB")
    iw, ih = im.size
    scale = max(target_w / iw, target_h / ih) * 1.04
    nw, nh = int(round(iw * scale)), int(round(ih * scale))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    left = (nw - target_w) // 2
    top = max(0, min(nh - target_h, (nh - target_h) // 2 + int(shift_y_ratio * target_h)))
    im = im.crop((left, top, left + target_w, top + target_h))

    if mode == "youtube_viral":
        im = ImageEnhance.Color(im).enhance(float(mode_cfg.get("saturation_boost", 1.26)))
        im = ImageEnhance.Sharpness(im).enhance(float(mode_cfg.get("sharpness_boost", 1.32)))

    arr = np.asarray(im, dtype=np.float32) / 255.0
    contrast = (
        1.05
        if mode == "storybook"
        else (float(mode_cfg.get("contrast_boost", 1.20)) if mode == "youtube_viral" else (1.16 if mode == "netflix" else 1.12))
    )
    arr = np.clip((arr - 0.5) * contrast + 0.5, 0.0, 1.0)

    yy, xx = np.mgrid[0:target_h, 0:target_w]
    x_norm = xx / float(target_w)
    y_norm = yy / float(target_h)

    if mode == "netflix":
        # Subtle deep-shadow cinema grade + smooth theater gradient (no harsh box edges)
        dark_rgb = np.array([8 / 255.0, 8 / 255.0, 11 / 255.0], dtype=np.float32)
        strength = float(mode_cfg.get("scrim_strength", 0.90))
        nx = (x_norm - 0.5) * 2.0
        ny = (y_norm - 0.5) * 2.0
        vig = np.clip(1.0 - 0.26 * (nx ** 2 + ny ** 2 * 0.8), 0.58, 1.0)
        arr *= vig[..., None]
        if target_w > target_h:
            if side == "right":
                mask = np.clip((x_norm - 0.36) / 0.36, 0.0, 1.0) ** 1.35
            else:
                mask = np.clip((0.64 - x_norm) / 0.36, 0.0, 1.0) ** 1.35
            bot_edge = np.clip((y_norm - 0.72) / 0.28, 0.0, 1.0) ** 1.6 * 0.45
            mask = np.clip(np.maximum(mask, bot_edge), 0.0, 1.0)
        else:
            if layout == "top":
                mask = np.clip((0.48 - y_norm) / 0.38, 0.0, 1.0) ** 1.35
                bot_fade = np.clip((y_norm - 0.82) / 0.18, 0.0, 1.0) ** 1.6 * 0.35
                mask = np.clip(np.maximum(mask, bot_fade), 0.0, 1.0)
            else:
                mask = np.clip((y_norm - 0.46) / 0.38, 0.0, 1.0) ** 1.30
                top_fade = np.clip((0.20 - y_norm) / 0.20, 0.0, 1.0) ** 1.5 * 0.38
                mask = np.clip(np.maximum(mask, top_fade), 0.0, 1.0)
        blend = (strength * mask)[..., None]
        arr = arr * (1.0 - blend) + dark_rgb[None, None, :] * blend
    elif mode == "storybook":
        # Warm soft cream atmospheric wash on text half—never harsh black soot
        warm_rgb = np.array(_parse_hex_rgb(mode_cfg.get("warm_scrim_hex", "#FFF9F0")), dtype=np.float32) / 255.0
        strength = float(mode_cfg.get("scrim_strength", 0.78))
        if layout == "top":
            mask = np.clip((0.50 - y_norm) / 0.36, 0.0, 1.0) ** 1.25
        else:
            mask = np.clip((y_norm - 0.48) / 0.34, 0.0, 1.0) ** 1.25
        blend = (strength * mask)[..., None]
        arr = arr * (1.0 - blend) + warm_rgb[None, None, :] * blend
    elif mode == "cinema_16_9":
        # Dramatic atmospheric side-scrim leaving opposite side luminous
        strength = float(mode_cfg.get("scrim_strength", 0.84))
        dark_rgb = np.array([10 / 255.0, 9 / 255.0, 12 / 255.0], dtype=np.float32)
        if side == "right":
            side_mask = np.clip((x_norm - 0.34) / 0.34, 0.0, 1.0) ** 1.35
        else:
            side_mask = np.clip((0.66 - x_norm) / 0.34, 0.0, 1.0) ** 1.35
        nx = (x_norm - 0.5) * 2.0
        ny = (y_norm - 0.5) * 2.0
        vig = np.clip(1.0 - 0.24 * (nx ** 2 + ny ** 2), 0.62, 1.0)
        arr *= vig[..., None]
        blend = (strength * side_mask)[..., None]
        arr = arr * (1.0 - blend) + dark_rgb[None, None, :] * blend
    elif mode == "youtube_viral":
        # Subject spotlight rim lift + high-contrast text-side scrim
        dark_rgb = np.array([10 / 255.0, 11 / 255.0, 16 / 255.0], dtype=np.float32)
        strength = float(mode_cfg.get("scrim_strength", 0.78))
        if target_w > target_h:
            spot_x, spot_y = (0.30, 0.44) if side == "right" else (0.70, 0.44)
            text_mask = (
                np.clip((x_norm - 0.36) / 0.36, 0.0, 1.0) ** 1.25
                if side == "right"
                else np.clip((0.64 - x_norm) / 0.36, 0.0, 1.0) ** 1.25
            )
        else:
            spot_x, spot_y = (0.50, 0.60) if layout == "top" else (0.50, 0.38)
            text_mask = (
                np.clip((0.50 - y_norm) / 0.38, 0.0, 1.0) ** 1.25
                if layout == "top"
                else np.clip((y_norm - 0.46) / 0.38, 0.0, 1.0) ** 1.25
            )
        dist2 = ((x_norm - spot_x) ** 2) * 1.6 + ((y_norm - spot_y) ** 2) * 1.4
        spotlight = np.exp(-dist2 / 0.22) * 0.14
        arr = np.clip(arr * (1.0 + spotlight[..., None]), 0.0, 1.0)
        nx = (x_norm - 0.5) * 2.0
        ny = (y_norm - 0.5) * 2.0
        vig = np.clip(1.0 - 0.20 * (nx ** 2 + ny ** 2), 0.68, 1.0)
        arr *= vig[..., None]
        blend = (strength * text_mask)[..., None]
        arr = arr * (1.0 - blend) + dark_rgb[None, None, :] * blend
    else:
        nx = (x_norm - 0.5) * 2.0
        ny = (y_norm - 0.5) * 2.0
        vig = np.clip(1.0 - 0.28 * (nx ** 2 + ny ** 2 * 0.7), 0.55, 1.0)
        arr *= vig[..., None]
        if layout == "top":
            top_scrim = np.clip((0.52 - y_norm) / 0.42, 0.0, 1.0) ** 1.35
            arr *= (1.0 - 0.68 * top_scrim[..., None])
            bot_scrim = np.clip((y_norm - 0.80) / 0.20, 0.0, 1.0) ** 1.5
            arr *= (1.0 - 0.22 * bot_scrim[..., None])
        else:
            bot_scrim = np.clip((y_norm - 0.45) / 0.36, 0.0, 1.0) ** 1.45
            arr *= (1.0 - 0.72 * bot_scrim[..., None])
            top_scrim = np.clip((0.24 - y_norm) / 0.24, 0.0, 1.0) ** 1.5
            arr *= (1.0 - 0.42 * top_scrim[..., None])

    rng = np.random.default_rng(312)
    grain_sigma = 0.006 if mode == "storybook" else 0.012
    arr = np.clip(arr + rng.normal(0.0, grain_sigma, arr.shape), 0.0, 1.0)
    return Image.fromarray((arr * 255).astype(np.uint8), mode="RGB").convert("RGBA")


def _draw_shadow_text(
    canvas: Image.Image,
    pos: tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int, int],
    shadow_color: tuple[int, int, int, int] = (0, 0, 0, 230),
    shadow_offset: tuple[int, int] = (0, 7),
    shadow_blur: int = 16,
) -> None:
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.text((pos[0] + shadow_offset[0], pos[1] + shadow_offset[1]), text, font=font, fill=shadow_color)
    sh = sh.filter(ImageFilter.GaussianBlur(radius=shadow_blur))
    canvas.alpha_composite(sh)
    ImageDraw.Draw(canvas).text(pos, text, font=font, fill=fill)


def _draw_viral_stroke_text(
    canvas: Image.Image,
    pos: tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int, int],
    stroke_width: int = 9,
    stroke_fill: tuple[int, int, int, int] = (10, 10, 14, 255),
) -> None:
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text(
        (pos[0] + 5, pos[1] + 9),
        text,
        font=font,
        fill=(0, 0, 0, 235),
        stroke_width=stroke_width + 2,
        stroke_fill=(0, 0, 0, 235),
    )
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(radius=6)))
    ImageDraw.Draw(canvas).text(
        pos,
        text,
        font=font,
        fill=fill,
        stroke_width=stroke_width,
        stroke_fill=stroke_fill,
    )


def _draw_tilted_viral_pill(
    canvas: Image.Image,
    center_x: int,
    y_top: int,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill_rgb: tuple[int, int, int],
    text_fill: tuple[int, int, int, int],
    angle_deg: float = 2.0,
) -> int:
    ar, ag, ab = fill_rgb
    b = _measure(text, font)
    tw, th = b[2] - b[0], b[3] - b[1]
    pad_x, pad_y = 36, 20
    margin = 44
    pw = tw + pad_x * 2 + margin * 2
    ph = th + pad_y * 2 + margin * 2
    layer = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    rect = [margin, margin, pw - margin, ph - margin]
    # Hard offset pop shadow behind pill
    ld.rounded_rectangle(
        [rect[0] + 7, rect[1] + 9, rect[2] + 7, rect[3] + 9],
        radius=16,
        fill=(0, 0, 0, 230),
    )
    ld.rounded_rectangle(
        rect,
        radius=16,
        fill=(ar, ag, ab, 255),
        outline=(10, 10, 14, 255),
        width=5,
    )
    tx = (pw - tw) // 2 - b[0]
    ty = margin + pad_y - b[1]
    ld.text((tx, ty), text, font=font, fill=text_fill)
    tilted = layer.rotate(angle_deg, resample=Image.Resampling.BICUBIC, expand=True)
    paste_x = center_x - tilted.width // 2
    paste_y = y_top - margin
    canvas.alpha_composite(tilted, (paste_x, paste_y))
    return paste_y + tilted.height - margin


def _draw_spaced(
    canvas: Image.Image,
    center_x: int,
    y: int,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int, int],
    shadow_color: tuple[int, int, int, int] = (0, 0, 0, 180),
    tracking: int = 6,
) -> None:
    widths = [_measure(ch, font)[2] - _measure(ch, font)[0] for ch in text]
    total_w = sum(widths) + tracking * max(0, len(text) - 1)
    x = center_x - total_w // 2
    for ch, cw in zip(text, widths):
        _draw_shadow_text(
            canvas,
            (x, y),
            ch,
            font,
            fill,
            shadow_color=shadow_color,
            shadow_offset=(0, 3),
            shadow_blur=8,
        )
        x += cw + tracking


def generate_thumbnail(
    image_path: Path,
    out_path: Path,
    eyebrow: str,
    line1: str,
    line2: str,
    highlight: str,
    sub: str = "",
    accent_hex: str | None = None,
    shift_y: float = -0.03,
    layout: str = "bottom",
    mode: str = "auto",
    ratio: str = "auto",
    side: str = "left",
    storyboard_path: Path | None = None,
) -> Path:
    persona = _load_persona()
    resolved_mode, resolved_ratio = resolve_mode_and_ratio(mode, ratio, storyboard_path)
    mode_cfg = persona.get("modes", {}).get(resolved_mode, {})

    w, h = (1920, 1080) if resolved_ratio == "16:9" else (1080, 1920)
    resolved_accent = accent_hex or mode_cfg.get("accent_hex", "#F4B852")
    ar, ag, ab = _parse_hex_rgb(resolved_accent)

    canvas = _prepare_canvas(
        image_path, w, h, resolved_mode, layout, side, shift_y, mode_cfg
    )

    if resolved_mode == "storybook":
        font_main = FONT_STORYBOOK_BOLD
        tr, tg, tb = _parse_hex_rgb(mode_cfg.get("text_hex", "#241D1B"))
        pr, pg, pb = _parse_hex_rgb(mode_cfg.get("pill_text_hex", "#241D1B"))
        er, eg, eb = _parse_hex_rgb(mode_cfg.get("eyebrow_hex", "#5C4B45"))
        text_fill = (tr, tg, tb, 255)
        pill_text_fill = (pr, pg, pb, 255)
        eyebrow_fill = (er, eg, eb, 235)
        shadow_col = (255, 252, 246, 235)
        shadow_off = (0, 2)
        shadow_blur = 10
        pill_radius = 22
    elif resolved_mode == "cinema_16_9":
        font_main = FONT_CINEMA_BOLD
        tr, tg, tb = _parse_hex_rgb(mode_cfg.get("text_hex", "#F6F3EC"))
        pr, pg, pb = _parse_hex_rgb(mode_cfg.get("pill_text_hex", "#FFFFFF"))
        text_fill = (tr, tg, tb, 255)
        pill_text_fill = (pr, pg, pb, 255)
        eyebrow_fill = (235, 228, 214, 220)
        shadow_col = (0, 0, 0, 240)
        shadow_off = (0, 8)
        shadow_blur = 18
        pill_radius = 14
    else:
        font_main = FONT_EDITORIAL_BOLD
        tr, tg, tb = _parse_hex_rgb(mode_cfg.get("text_hex", "#F6F3EC"))
        pr, pg, pb = _parse_hex_rgb(mode_cfg.get("pill_text_hex", "#121110"))
        text_fill = (tr, tg, tb, 255)
        pill_text_fill = (pr, pg, pb, 255)
        eyebrow_fill = (235, 228, 214, 235)
        shadow_col = (0, 0, 0, 230)
        shadow_off = (0, 7)
        shadow_blur = 16
        pill_radius = 16

    if resolved_mode == "youtube_viral":
        font_main = FONT_VIRAL_BOLD
        tr, tg, tb = _parse_hex_rgb(mode_cfg.get("text_hex", "#FFFFFF"))
        pr, pg, pb = _parse_hex_rgb(mode_cfg.get("pill_text_hex", "#111111"))
        text_fill = (tr, tg, tb, 255)
        pill_text_fill = (pr, pg, pb, 255)
        is_wide = w > h
        max_tw = 820 if is_wide else 930
        f_l1 = _fit_font(font_main, line1.upper(), max_width=max_tw, start_size=112 if is_wide else 98)
        f_l2 = _fit_font(font_main, line2.upper(), max_width=max_tw, start_size=112 if is_wide else 98) if line2.strip() else None
        f_hi = _fit_font(font_main, highlight.upper(), max_width=max_tw - 60, start_size=104 if is_wide else 92)

        if is_wide:
            margin_x = 96
            y_cursor = 265 if f_l2 else 330

            def _vx(width_px: int, bbox_x0: int) -> int:
                return (w - margin_x - width_px - bbox_x0) if side == "right" else (margin_x - bbox_x0)

            b1 = _measure(line1.upper(), f_l1)
            w1, h1 = b1[2] - b1[0], b1[3] - b1[1]
            _draw_viral_stroke_text(canvas, (_vx(w1, b1[0]), y_cursor), line1.upper(), f_l1, text_fill, stroke_width=10)
            y_cursor += h1 + 26

            if f_l2 and line2.strip():
                b2 = _measure(line2.upper(), f_l2)
                w2, h2 = b2[2] - b2[0], b2[3] - b2[1]
                _draw_viral_stroke_text(canvas, (_vx(w2, b2[0]), y_cursor), line2.upper(), f_l2, text_fill, stroke_width=10)
                y_cursor += h2 + 34
            else:
                y_cursor += 14

            kw = highlight.upper()
            bk = _measure(kw, f_hi)
            wk = bk[2] - bk[0]
            cx = (w - margin_x - (wk + 72) // 2) if side == "right" else (margin_x + (wk + 72) // 2)
            _draw_tilted_viral_pill(canvas, cx, y_cursor, kw, f_hi, (ar, ag, ab), pill_text_fill, angle_deg=2.2)
        else:
            y_cursor = 340 if layout == "top" else (1230 if f_l2 else 1295)
            b1 = _measure(line1.upper(), f_l1)
            w1, h1 = b1[2] - b1[0], b1[3] - b1[1]
            _draw_viral_stroke_text(canvas, ((w - w1) // 2 - b1[0], y_cursor), line1.upper(), f_l1, text_fill, stroke_width=9)
            y_cursor += h1 + 24

            if f_l2 and line2.strip():
                b2 = _measure(line2.upper(), f_l2)
                w2, h2 = b2[2] - b2[0], b2[3] - b2[1]
                _draw_viral_stroke_text(canvas, ((w - w2) // 2 - b2[0], y_cursor), line2.upper(), f_l2, text_fill, stroke_width=9)
                y_cursor += h2 + 32
            else:
                y_cursor += 12

            _draw_tilted_viral_pill(canvas, w // 2, y_cursor, highlight.upper(), f_hi, (ar, ag, ab), pill_text_fill, angle_deg=2.2)

        out_path.parent.mkdir(parents=True, exist_ok=True)
        canvas.convert("RGB").save(out_path, quality=95)
        print(f"[THUMB OK] mode={resolved_mode} ratio={resolved_ratio} -> {out_path}", flush=True)
        return out_path

    if resolved_mode == "netflix":
        font_main = FONT_NETFLIX_SERIF
        tr, tg, tb = _parse_hex_rgb(mode_cfg.get("text_hex", "#F5F2EB"))
        er, eg, eb = _parse_hex_rgb(mode_cfg.get("eyebrow_hex", "#D4D0C8"))
        text_fill = (tr, tg, tb, 255)
        eyebrow_fill = (er, eg, eb, 235)
        shadow_col = (0, 0, 0, 245)
        shadow_off = (0, 9)
        shadow_blur = 22
        is_wide = w > h

        tag_text = eyebrow.strip()
        if tag_text == "DIARY · KALAMANA BERCERITA":
            tag_text = mode_cfg.get("default_eyebrow", "KALAMANA · ORIGINAL")

        f_eyebrow = ImageFont.truetype(str(FONT_MONO), 23 if not is_wide else 22)
        max_tw = 860 if is_wide else 940
        f_l1 = _fit_font(font_main, line1.upper(), max_width=max_tw, start_size=88 if is_wide else 78)
        f_l2 = _fit_font(font_main, line2.upper(), max_width=max_tw, start_size=88 if is_wide else 78) if line2.strip() else None
        f_hi = _fit_font(font_main, highlight.upper(), max_width=max_tw, start_size=104 if is_wide else 92)
        f_sub = _fit_font(FONT_SEMI, sub, max_width=max_tw, start_size=28, min_size=22) if sub.strip() else None

        if is_wide:
            margin_x = 110
            y_cursor = 320 if f_l2 else 360

            def _nx(width_px: int, bbox_x0: int) -> int:
                return (w - margin_x - width_px - bbox_x0) if side == "right" else (margin_x - bbox_x0)

            if tag_text:
                bt = _measure(tag_text.upper(), f_eyebrow)
                tag_w = (len(tag_text) * 4) + (bt[2] - bt[0])
                bar_x = (w - margin_x - tag_w - 22) if side == "right" else margin_x
                ImageDraw.Draw(canvas).rounded_rectangle(
                    [bar_x, y_cursor - 54, bar_x + 6, y_cursor - 28],
                    radius=2,
                    fill=(ar, ag, ab, 255),
                )
                _draw_shadow_text(
                    canvas,
                    (bar_x + 18, y_cursor - 55),
                    "  ".join(tag_text.upper()),
                    f_eyebrow,
                    eyebrow_fill,
                    shadow_color=shadow_col,
                    shadow_offset=(0, 3),
                    shadow_blur=8,
                )

            b1 = _measure(line1.upper(), f_l1)
            w1, h1 = b1[2] - b1[0], b1[3] - b1[1]
            _draw_shadow_text(canvas, (_nx(w1, b1[0]), y_cursor), line1.upper(), f_l1, text_fill, shadow_col, shadow_off, shadow_blur)
            y_cursor += h1 + 22

            if f_l2 and line2.strip():
                b2 = _measure(line2.upper(), f_l2)
                w2, h2 = b2[2] - b2[0], b2[3] - b2[1]
                _draw_shadow_text(canvas, (_nx(w2, b2[0]), y_cursor), line2.upper(), f_l2, text_fill, shadow_col, shadow_off, shadow_blur)
                y_cursor += h2 + 24

            kw = highlight.upper()
            bk = _measure(kw, f_hi)
            wk, hk = bk[2] - bk[0], bk[3] - bk[1]
            kx = _nx(wk, bk[0])
            # Zero pill box — theatrical title accent in crisp warm ivory with thin Netflix crimson rule below
            _draw_shadow_text(canvas, (kx, y_cursor), kw, f_hi, text_fill, shadow_col, shadow_off, shadow_blur)
            rule_y = y_cursor + bk[3] + 24
            rule_x0 = (w - margin_x - 130) if side == "right" else margin_x
            ImageDraw.Draw(canvas).rounded_rectangle(
                [rule_x0, rule_y, rule_x0 + 130, rule_y + 4],
                radius=2,
                fill=(ar, ag, ab, 240),
            )
            if f_sub and sub.strip():
                bs = _measure(sub, f_sub)
                ws = bs[2] - bs[0]
                _draw_shadow_text(canvas, (_nx(ws, bs[0]), rule_y + 22), sub, f_sub, eyebrow_fill, shadow_col, (0, 4), 10)
        else:
            # 9:16 Netflix Vertical Movie Poster (IG 3:4 profile-grid safe zone)
            y_start = 365 if layout == "top" else (1235 if f_l2 else 1295)
            if tag_text:
                _draw_spaced(
                    canvas,
                    w // 2,
                    y_start - 56,
                    tag_text.upper(),
                    f_eyebrow,
                    eyebrow_fill,
                    shadow_color=shadow_col,
                    tracking=7,
                )

            y_cursor = y_start
            b1 = _measure(line1.upper(), f_l1)
            w1, h1 = b1[2] - b1[0], b1[3] - b1[1]
            _draw_shadow_text(canvas, ((w - w1) // 2 - b1[0], y_cursor), line1.upper(), f_l1, text_fill, shadow_col, shadow_off, shadow_blur)
            y_cursor += h1 + 20

            if f_l2 and line2.strip():
                b2 = _measure(line2.upper(), f_l2)
                w2, h2 = b2[2] - b2[0], b2[3] - b2[1]
                _draw_shadow_text(canvas, ((w - w2) // 2 - b2[0], y_cursor), line2.upper(), f_l2, text_fill, shadow_col, shadow_off, shadow_blur)
                y_cursor += h2 + 22

            kw = highlight.upper()
            bk = _measure(kw, f_hi)
            wk, hk = bk[2] - bk[0], bk[3] - bk[1]
            _draw_shadow_text(canvas, ((w - wk) // 2 - bk[0], y_cursor), kw, f_hi, text_fill, shadow_col, shadow_off, shadow_blur)
            rule_y = y_cursor + bk[3] + 24
            ImageDraw.Draw(canvas).rounded_rectangle(
                [w // 2 - 64, rule_y, w // 2 + 64, rule_y + 4],
                radius=2,
                fill=(ar, ag, ab, 240),
            )
            if f_sub and sub.strip():
                bs = _measure(sub, f_sub)
                ws = bs[2] - bs[0]
                _draw_shadow_text(canvas, ((w - ws) // 2 - bs[0], rule_y + 22), sub, f_sub, eyebrow_fill, shadow_col, (0, 4), 10)
    elif resolved_mode == "cinema_16_9":
        # 16:9 side-aligned composition (clear of center subject & YouTube bottom-right badge)
        block_max_w = 880
        f_l1 = _fit_font(font_main, line1.upper(), max_width=block_max_w, start_size=96)
        f_l2 = _fit_font(font_main, line2.upper(), max_width=block_max_w, start_size=96) if line2.strip() else None
        f_hi = _fit_font(font_main, highlight.upper(), max_width=840, start_size=104)
        f_sub = _fit_font(FONT_SEMI, sub, max_width=block_max_w, start_size=30, min_size=22) if sub.strip() else None

        margin_x = 100
        y_cursor = 260 if f_l2 else 320

        def _x_pos(width_px: int, bbox_x0: int) -> int:
            return (w - margin_x - width_px - bbox_x0) if side == "right" else (margin_x - bbox_x0)

        b1 = _measure(line1.upper(), f_l1)
        w1, h1 = b1[2] - b1[0], b1[3] - b1[1]
        _draw_shadow_text(canvas, (_x_pos(w1, b1[0]), y_cursor), line1.upper(), f_l1, text_fill, shadow_col, shadow_off, shadow_blur)
        y_cursor += h1 + 28

        if f_l2 and line2.strip():
            b2 = _measure(line2.upper(), f_l2)
            w2, h2 = b2[2] - b2[0], b2[3] - b2[1]
            _draw_shadow_text(canvas, (_x_pos(w2, b2[0]), y_cursor), line2.upper(), f_l2, text_fill, shadow_col, shadow_off, shadow_blur)
            y_cursor += h2 + 36
        else:
            y_cursor += 12

        kw = highlight.upper()
        bk = _measure(kw, f_hi)
        wk, hk = bk[2] - bk[0], bk[3] - bk[1]
        pad_x, pad_y = 34, 20
        kx = _x_pos(wk, bk[0])
        box_l = kx + bk[0] - pad_x
        box_r = kx + bk[2] + pad_x
        box_t = y_cursor + bk[1] - pad_y
        box_b = y_cursor + bk[3] + pad_y

        glow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        ImageDraw.Draw(glow).rounded_rectangle([box_l - 6, box_t - 6, box_r + 6, box_b + 6], radius=pill_radius + 4, fill=(ar, ag, ab, 95))
        canvas.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=22)))

        draw = ImageDraw.Draw(canvas)
        draw.rounded_rectangle([box_l, box_t, box_r, box_b], radius=pill_radius, fill=(ar, ag, ab, 255))
        draw.text((kx, y_cursor), kw, font=f_hi, fill=pill_text_fill)

        if f_sub and sub.strip():
            bs = _measure(sub, f_sub)
            ws = bs[2] - bs[0]
            _draw_shadow_text(canvas, (_x_pos(ws, bs[0]), box_b + 34), sub, f_sub, text_fill, shadow_col, (0, 4), 10)
    else:
        # 9:16 Instagram 3:4 profile-grid safe composition
        f_eyebrow = ImageFont.truetype(str(FONT_MONO), 26)
        f_l1 = _fit_font(font_main, line1.upper(), max_width=940, start_size=84)
        f_l2 = _fit_font(font_main, line2.upper(), max_width=940, start_size=84) if line2.strip() else None
        f_hi = _fit_font(font_main, highlight.upper(), max_width=880, start_size=92)
        f_sub = _fit_font(FONT_SEMI, sub, max_width=920, start_size=30, min_size=22) if sub.strip() else None

        show_eyebrow = bool(mode_cfg.get("show_eyebrow", True))
        pill_y = 285
        if show_eyebrow and eyebrow.strip():
            _draw_spaced(
                canvas,
                w // 2,
                pill_y,
                eyebrow.strip().upper(),
                f_eyebrow,
                eyebrow_fill,
                shadow_color=shadow_col,
                tracking=6,
            )
            bar_col = (ar, ag, ab, 240) if resolved_mode == "editorial" else (tr, tg, tb, 180)
            ImageDraw.Draw(canvas).rounded_rectangle(
                [w // 2 - 48, pill_y + 44, w // 2 + 48, pill_y + 48], radius=2, fill=bar_col
            )

        if layout == "top":
            y_cursor = 385 if f_l2 else 425
        else:
            y_cursor = 1175 if f_l2 else 1235

        b1 = _measure(line1.upper(), f_l1)
        w1, h1 = b1[2] - b1[0], b1[3] - b1[1]
        _draw_shadow_text(canvas, ((w - w1) // 2 - b1[0], y_cursor), line1.upper(), f_l1, text_fill, shadow_col, shadow_off, shadow_blur)
        y_cursor += h1 + 26

        if f_l2 and line2.strip():
            b2 = _measure(line2.upper(), f_l2)
            w2, h2 = b2[2] - b2[0], b2[3] - b2[1]
            _draw_shadow_text(canvas, ((w - w2) // 2 - b2[0], y_cursor), line2.upper(), f_l2, text_fill, shadow_col, shadow_off, shadow_blur)
            y_cursor += h2 + 34
        else:
            y_cursor += 12

        kw = highlight.upper()
        bk = _measure(kw, f_hi)
        wk, hk = bk[2] - bk[0], bk[3] - bk[1]
        pad_x, pad_y = 34, 18
        box_l = (w - wk) // 2 - pad_x
        box_r = (w + wk) // 2 + pad_x
        box_t = y_cursor + bk[1] - pad_y
        box_b = y_cursor + bk[3] + pad_y

        glow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        ImageDraw.Draw(glow).rounded_rectangle(
            [box_l - 6, box_t - 6, box_r + 6, box_b + 6],
            radius=pill_radius + 4,
            fill=(ar, ag, ab, 75 if resolved_mode == "storybook" else 110),
        )
        canvas.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=20)))

        draw = ImageDraw.Draw(canvas)
        if resolved_mode == "storybook":
            draw.rounded_rectangle(
                [box_l, box_t, box_r, box_b],
                radius=pill_radius,
                fill=(ar, ag, ab, 255),
                outline=(tr, tg, tb, 220),
                width=3,
            )
        else:
            draw.rounded_rectangle([box_l, box_t, box_r, box_b], radius=pill_radius, fill=(ar, ag, ab, 255))
        draw.text(((w - wk) // 2 - bk[0], y_cursor), kw, font=f_hi, fill=pill_text_fill)

        if f_sub and sub.strip():
            bs = _measure(sub, f_sub)
            ws = bs[2] - bs[0]
            _draw_shadow_text(canvas, ((w - ws) // 2 - bs[0], box_b + 34), sub, f_sub, text_fill, shadow_col, (0, 4), 10)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out_path, quality=95)
    print(f"[THUMB OK] mode={resolved_mode} ratio={resolved_ratio} -> {out_path}", flush=True)
    return out_path


def main() -> int:
    ap = argparse.ArgumentParser(description="YaxStudio Adaptive Cover Generator (Editorial / Storybook / Cinema 16:9).")
    ap.add_argument("--image", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--storyboard", default="", help="Optional storyboard.json path for automatic mode & ratio detection.")
    ap.add_argument("--mode", choices=["auto", "editorial", "storybook", "cinema_16_9", "netflix", "youtube_viral"], default="auto")
    ap.add_argument("--ratio", choices=["auto", "9:16", "16:9"], default="auto")
    ap.add_argument("--side", choices=["left", "right"], default="left", help="Text side for cinema_16_9.")
    ap.add_argument("--eyebrow", default="DIARY · KALAMANA BERCERITA")
    ap.add_argument("--line1", required=True)
    ap.add_argument("--line2", default="")
    ap.add_argument("--highlight", required=True)
    ap.add_argument("--sub", default="")
    ap.add_argument("--accent", default="", help="Optional hex override (e.g. #F4B852).")
    ap.add_argument("--shift-y", type=float, default=-0.03)
    ap.add_argument("--layout", choices=["bottom", "top"], default="bottom")
    args = ap.parse_args()

    generate_thumbnail(
        image_path=Path(args.image),
        out_path=Path(args.out),
        eyebrow=args.eyebrow,
        line1=args.line1,
        line2=args.line2,
        highlight=args.highlight,
        sub=args.sub,
        accent_hex=args.accent.strip() or None,
        shift_y=args.shift_y,
        layout=args.layout,
        mode=args.mode,
        ratio=args.ratio,
        side=args.side,
        storyboard_path=Path(args.storyboard) if args.storyboard.strip() else None,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
