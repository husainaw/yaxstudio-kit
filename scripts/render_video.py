#!/usr/bin/env python3
"""
YaxStudio (Shuimo 2.5D Studio) - Native Antigravity Video Renderer v2 (Long-Form Ready)
Supports 30s Shorts up to 10+ minute YouTube Long-Form videos via:
  - Multi-core parallel shot rendering (--workers, --fast)
  - Automatic Chapter Chunking (--chunk-size) to prevent RAM/CLI overflow on 60+ shots
  - Scalable master VO audio stitching (unlimited shots)
  - Hybrid Veo MP4 clips + 2.5D Ken Burns/Parallax images + Xuan rice-paper texture
  - PlayRes-aware ASS subtitle overlays (--subtitle-style box|outline|none)
"""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent


def load_json(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def probe_duration(path: Path) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path)
    ], text=True).strip()
    return float(out)


def run_ffmpeg(cmd: list[str], desc: str) -> None:
    print(f"[FFMPEG] {desc}...")
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0:
        print(proc.stderr[-1500:], file=sys.stderr)
        raise RuntimeError(f"FFmpeg failed during: {desc}")


def generate_xuan_paper_texture(width: int, height: int, out_path: Path) -> Path:
    """Create a procedural warm Xuan rice-paper texture for subtle compositing."""
    rng = np.random.default_rng(42)
    base = np.full((height, width, 3), [232, 222, 200], dtype=np.float32)
    grain = rng.normal(0, 10, (height, width, 1)).astype(np.float32)
    h_fibers = rng.normal(0, 4, (height, 1, 1)).astype(np.float32)
    v_fibers = rng.normal(0, 3, (1, width, 1)).astype(np.float32)
    paper = np.clip(base + grain + h_fibers + v_fibers, 0, 255).astype(np.uint8)
    img = Image.fromarray(paper, mode="RGB").filter(ImageFilter.GaussianBlur(radius=0.5))
    img.save(out_path)
    return out_path


def generate_demo_assets(story: dict, width: int, height: int, assets_dir: Path) -> None:
    """Generate procedural ink-wash placeholder artwork so the pipeline can be verified immediately."""
    img_dir = assets_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    palette_map = [
        (36, 138, 122),
        (214, 158, 66),
        (178, 52, 46),
    ]

    for idx, shot in enumerate(story["shots"]):
        out_img = img_dir / f"{shot['id']}.png"
        rng = np.random.default_rng(100 + idx)
        canvas = np.full((height, width, 3), [226, 214, 190], dtype=np.float32)
        canvas += rng.normal(0, 9, (height, width, 1))

        yy, xx = np.mgrid[0:height, 0:width]
        nx, ny = xx / width, yy / height
        ink_mask = np.clip((ny * 0.75 + (1 - nx) * 0.35 - 0.25) * 1.4, 0, 1)
        canvas = canvas * (1 - ink_mask[..., None] * 0.78) + np.array([24, 22, 20]) * (ink_mask[..., None] * 0.78)

        acc = np.array(palette_map[idx % len(palette_map)], dtype=np.float32)
        cx, cy = (0.65 if idx % 3 == 0 else 0.45 if idx % 3 == 1 else 0.5), 0.45
        dist = np.sqrt((nx - cx) ** 2 + (ny - cy) ** 2)
        glow = np.exp(-(dist ** 2) / 0.08)[..., None] * 0.55
        canvas = canvas * (1 - glow) + acc * glow

        pil_img = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8), mode="RGB")
        draw = ImageDraw.Draw(pil_img, "RGBA")

        for _ in range(18):
            x0 = int(rng.integers(0, width))
            w_stroke = int(rng.integers(6, 36))
            alpha = int(rng.integers(25, 95))
            draw.rectangle([x0, 0, x0 + w_stroke, height], fill=(18, 16, 15, alpha))

        r = min(width, height) // 5
        px, py = int(cx * width), int(cy * height)
        draw.ellipse([px - r, py - r, px + r, py + r], outline=(15, 14, 14, 210), width=14)
        draw.ellipse([px - r // 2, py - r // 2, px + r // 2, py + r // 2], fill=(20, 18, 18, 175))

        for _ in range(35):
            px_p = int(rng.integers(0, width))
            py_p = int(rng.integers(0, height))
            rx_p = int(rng.integers(4, 18))
            ry_p = int(rng.integers(2, 8))
            draw.ellipse([px_p, py_p, px_p + rx_p, py_p + ry_p], fill=(15, 13, 12, int(rng.integers(120, 230))))

        pil_img = pil_img.filter(ImageFilter.GaussianBlur(radius=0.6))
        pil_img.save(out_img)
        print(f"[DEMO] Created ink-wash frame: {out_img}")


def camera_filter(camera: str, width: int, height: int, fps: int, duration: float, fast: bool = False) -> str:
    """Build smooth 2.5D Ken Burns / Parallax zoompan expression for FFmpeg."""
    frames = max(1, int(round(duration * fps)))
    scale_mult = 1.25 if fast else 2.0
    sw = int(round(width * scale_mult)) // 2 * 2
    sh = int(round(height * scale_mult)) // 2 * 2

    if camera == "slow_dolly_in":
        z_expr = f"1+0.12*(on/{frames})"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = "ih/2-(ih/zoom/2)"
    elif camera == "slow_dolly_out":
        z_expr = f"1.14-0.12*(on/{frames})"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = "ih/2-(ih/zoom/2)"
    elif camera == "lateral_pan_right":
        z_expr = "1.10"
        x_expr = f"(iw-iw/zoom)*0.25 + (iw-iw/zoom)*0.5*(on/{frames})"
        y_expr = "ih/2-(ih/zoom/2)"
    elif camera == "lateral_pan_left":
        z_expr = "1.10"
        x_expr = f"(iw-iw/zoom)*0.75 - (iw-iw/zoom)*0.5*(on/{frames})"
        y_expr = "ih/2-(ih/zoom/2)"
    elif camera == "dramatic_push_eyes":
        z_expr = f"1+0.18*(on/{frames})"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = "(ih/2-(ih/zoom/2))*0.85"
    else:
        z_expr = f"1+0.08*(on/{frames})"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = "ih/2-(ih/zoom/2)"

    return (
        f"scale={sw}:{sh}:force_original_aspect_ratio=increase,"
        f"crop={sw}:{sh},"
        f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d={frames}:s={width}x{height}:fps={fps},"
        f"vignette=PI/5"
    )


def format_ass_time(seconds: float) -> str:
    cs = int(round((seconds - math.floor(seconds)) * 100))
    total = int(math.floor(seconds))
    if cs >= 100:
        cs -= 100
        total += 1
    s = total % 60
    m = (total // 60) % 60
    h = total // 3600
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def wrap_ass_text(text: str, max_chars: int) -> str:
    words = text.split()
    lines, cur = [], []
    for w in words:
        if cur and sum(len(x) for x in cur) + len(cur) + len(w) > max_chars:
            lines.append(" ".join(cur))
            cur = [w]
        else:
            cur.append(w)
    if cur:
        lines.append(" ".join(cur))
    return "\\N".join(lines)


def split_vo_chunks(text: str, start: float, end: float, max_chars: int) -> list[tuple[float, float, str]]:
    dur = max(0.8, end - start)
    if len(text) <= max_chars * 2:
        return [(start, end, wrap_ass_text(text, max_chars))]
    mid = len(text) // 2
    split_idx = -1
    for sep in (". ", "... ", ": ", ", "):
        pos = text.find(sep, max(10, mid - 25), min(len(text) - 8, mid + 25))
        if pos != -1:
            split_idx = pos + len(sep)
            break
    if split_idx == -1:
        split_idx = text.rfind(" ", 0, mid + 8)
    if split_idx <= 0:
        return [(start, end, wrap_ass_text(text, max_chars))]
    part1, part2 = text[:split_idx].strip(), text[split_idx:].strip()
    ratio = len(part1) / max(1, len(part1) + len(part2))
    t_mid = start + dur * ratio
    return [
        (start, t_mid - 0.05, wrap_ass_text(part1, max_chars)),
        (t_mid, end, wrap_ass_text(part2, max_chars)),
    ]


def compute_shot_timeline(shot_durations: list[float], xfade_dur: float, chunk_size: int) -> list[float]:
    """Compute exact start timestamp of every clip (index 0 = title card) accounting for chunk boundaries."""
    starts = [0.0]
    for i in range(1, len(shot_durations)):
        # Within a chunk clips overlap by xfade_dur; between chunks they concat cleanly without overlap
        is_chunk_boundary = (i % chunk_size == 0)
        step = shot_durations[i - 1] if is_chunk_boundary else (shot_durations[i - 1] - xfade_dur)
        starts.append(starts[-1] + step)
    return starts


def build_subtitles_ass(story: dict, plat: dict, shot_starts: list[float], out_ass: Path, sub_style_mode: str = "box") -> Path:
    width, height = plat["width"], plat["height"]
    font_size = plat["subtitle_font_size"]
    margin_v = plat["subtitle_margin_v"]
    margin_lr = max(60, int(width * 0.08))
    max_chars = 26 if height > width else 48

    if sub_style_mode == "outline":
        style_line = (
            f"Style: Default,Georgia,{font_size + 4},&H00FAF6EE,&H00FAF6EE,&H000D0B0A,&H80000000,"
            f"-1,0,0,0,100,100,0.8,0,1,4.5,2.5,2,{margin_lr},{margin_lr},{margin_v},1"
        )
    else:
        style_line = (
            f"Style: Default,Georgia,{font_size},&H00F4EFE4,&H00F4EFE4,&H0012100E,&H96000000,"
            f"-1,0,0,0,100,100,0.5,0,3,14,0,2,{margin_lr},{margin_lr},{margin_v},1"
        )

    header = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {width}",
        f"PlayResY: {height}",
        "WrapStyle: 2",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        style_line,
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]

    events = []
    for idx, shot in enumerate(story["shots"], start=1):
        dur = float(shot["duration"])
        start = shot_starts[idx] + 0.25
        end = shot_starts[idx] + dur - 0.35
        chunks = split_vo_chunks(shot["vo_text"].strip(), start, max(start + 0.8, end), max_chars)
        for c_start, c_end, c_text in chunks:
            events.append(
                f"Dialogue: 0,{format_ass_time(c_start)},{format_ass_time(c_end)},Default,,0,0,0,,{{\\fad(180,180)}}{c_text}"
            )

    out_ass.write_text("\n".join(header + events) + "\n", encoding="utf-8")
    return out_ass


def stitch_chunk(clips: list[Path], durations: list[float], xfade_dur: float, out_path: Path, preset: str) -> Path:
    if len(clips) == 1:
        run_ffmpeg(["ffmpeg", "-y", "-i", str(clips[0]), "-c", "copy", str(out_path)], f"Copy single clip chunk {out_path.name}")
        return out_path

    inputs = []
    for c in clips:
        inputs.extend(["-i", str(c)])

    filter_parts = []
    prev_label = "[0:v]"
    offset = durations[0] - xfade_dur
    for i in range(1, len(clips)):
        out_label = f"[v{i}]" if i < len(clips) - 1 else "[vout]"
        trans = "radial" if i == 1 else ("smoothleft" if i % 2 == 0 else "dissolve")
        filter_parts.append(f"{prev_label}[{i}:v]xfade=transition={trans}:duration={xfade_dur}:offset={offset:.3f}{out_label}")
        prev_label = out_label
        offset += durations[i] - xfade_dur

    run_ffmpeg([
        "ffmpeg", "-y", *inputs,
        "-filter_complex", ";".join(filter_parts),
        "-map", "[vout]", "-c:v", "libx264", "-preset", preset, "-crf", "19", "-pix_fmt", "yuv420p",
        str(out_path)
    ], f"Stitch chunk {out_path.name} ({len(clips)} clips)")
    return out_path


def build_master_vo_audio(story: dict, assets_dir: Path, shot_starts: list[float], total_duration: float, work_dir: Path) -> Path | None:
    """Build a single scalable WAV master track for unlimited shots (prevents amix CLI/RAM overflow)."""
    vo_entries = []
    for idx, shot in enumerate(story["shots"], start=1):
        for ext in (".mp3", ".wav", ".m4a"):
            cand = assets_dir / "audio" / f"{shot['id']}{ext}"
            if cand.exists():
                vo_entries.append((idx, shot["id"], cand, shot_starts[idx]))
                break

    if not vo_entries:
        return None

    # Create padded individual WAV slots and concat cleanly
    slot_files = []
    audio_tmp = work_dir / "_vo_slots"
    audio_tmp.mkdir(parents=True, exist_ok=True)

    # Leading silence up to first VO
    cursor = 0.0
    for n, (idx, sid, vo_path, target_start) in enumerate(vo_entries):
        gap = max(0.0, target_start - cursor)
        if gap > 0.02:
            sil_wav = audio_tmp / f"{n:03d}_gap.wav"
            run_ffmpeg([
                "ffmpeg", "-y", "-f", "lavfi", "-t", f"{gap:.3f}",
                "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
                "-c:a", "pcm_s16le", str(sil_wav)
            ], f"Pad VO silence ({gap:.2f}s)")
            slot_files.append(sil_wav)
            cursor += gap

        vo_wav = audio_tmp / f"{n:03d}_{sid}.wav"
        # Trim slightly if VO somehow exceeds next slot start
        max_len = (vo_entries[n + 1][3] - cursor - 0.05) if n + 1 < len(vo_entries) else (total_duration - cursor)
        max_len = max(0.5, max_len)
        run_ffmpeg([
            "ffmpeg", "-y", "-i", str(vo_path), "-t", f"{max_len:.3f}",
            "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(vo_wav)
        ], f"Normalize VO {sid}")
        slot_files.append(vo_wav)
        cursor += probe_duration(vo_wav)

    if total_duration - cursor > 0.05:
        tail_wav = audio_tmp / "999_tail.wav"
        run_ffmpeg([
            "ffmpeg", "-y", "-f", "lavfi", "-t", f"{total_duration - cursor:.3f}",
            "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
            "-c:a", "pcm_s16le", str(tail_wav)
        ], "Pad trailing VO silence")
        slot_files.append(tail_wav)

    concat_list = audio_tmp / "vo_concat.txt"
    concat_list.write_text(
        "\n".join(f"file '{p.resolve().as_posix()}'" for p in slot_files) + "\n",
        encoding="utf-8"
    )
    master_wav = work_dir / "vo_master.wav"
    run_ffmpeg([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
        "-c", "copy", str(master_wav)
    ], f"Assemble master VO track ({len(vo_entries)} clips)")
    return master_wav


def render_single_shot(idx: int, shot: dict, assets_dir: Path, work_dir: Path, paper_path: Path,
                       width: int, height: int, fps: int, fast: bool) -> tuple[int, Path, float]:
    sid = shot["id"]
    dur = float(shot["duration"])
    clip_src = assets_dir / "clips" / f"{sid}.mp4"
    img_png = assets_dir / "images" / f"{sid}.png"
    img_jpg = assets_dir / "images" / f"{sid}.jpg"
    out_clip = work_dir / f"{idx:03d}_{sid}.mp4"
    enc_preset = "veryfast" if fast else "fast"

    if clip_src.exists():
        vf = (
            f"[0:v]tpad=stop_mode=clone:stop_duration=10,"
            f"scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},fps={fps},vignette=PI/5[base];"
            f"[1:v]format=rgba,colorchannelmixer=aa=0.10[paper];"
            f"[base][paper]overlay=0:0:shortest=1,format=yuv420p[v]"
        )
        run_ffmpeg([
            "ffmpeg", "-y", "-i", str(clip_src),
            "-loop", "1", "-t", str(dur), "-i", str(paper_path),
            "-filter_complex", vf, "-map", "[v]", "-t", str(dur),
            "-c:v", "libx264", "-preset", enc_preset, "-crf", "20", str(out_clip)
        ], f"Process animated clip {sid}")
    else:
        img_src = img_png if img_png.exists() else img_jpg
        if not img_src.exists():
            raise FileNotFoundError(
                f"Missing asset for {sid}. Put image at {img_png} or video at {clip_src} (or run with --demo)."
            )
        cam_vf = camera_filter(shot.get("camera", "slow_dolly_in"), width, height, fps, dur, fast=fast)
        vf = (
            f"[0:v]{cam_vf}[base];"
            f"[1:v]format=rgba,colorchannelmixer=aa=0.12[paper];"
            f"[base][paper]overlay=0:0:shortest=1,format=yuv420p[v]"
        )
        run_ffmpeg([
            "ffmpeg", "-y", "-i", str(img_src),
            "-loop", "1", "-t", str(dur), "-i", str(paper_path),
            "-filter_complex", vf, "-map", "[v]", "-t", str(dur),
            "-c:v", "libx264", "-preset", enc_preset, "-crf", "20", str(out_clip)
        ], f"Render 2.5D shot {sid}")

    return idx, out_clip, dur


def render_project(storyboard_path: Path, assets_dir: Path, out_mp4: Path,
                   demo: bool = False, reuse_video: bool = False, subtitle_style: str = "box",
                   workers: int = 2, chunk_size: int = 10, fast: bool = False) -> Path:
    presets = load_json(ROOT / "config" / "presets.json")
    story = load_json(storyboard_path)

    platform_key = story.get("platform", "youtube_16_9")
    plat = presets["platforms"][platform_key]
    width, height, fps = plat["width"], plat["height"], plat["fps"]

    work_dir = out_mp4.parent / "_build"
    work_dir.mkdir(parents=True, exist_ok=True)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    title_dur = 2.2
    xfade_dur = 0.85
    merged_video = work_dir / "merged_video.mp4"
    shot_durations = [title_dur] + [float(s["duration"]) for s in story["shots"]]
    shot_starts = compute_shot_timeline(shot_durations, xfade_dur, chunk_size)

    if reuse_video and merged_video.exists():
        print(f"[REUSE] Using existing merged video: {merged_video}")
        total_duration = probe_duration(merged_video)
    else:
        if demo:
            generate_demo_assets(story, width, height, assets_dir)

        paper_path = generate_xuan_paper_texture(width, height, work_dir / "xuan_paper.png")

        # 1. Create Cross-Platform Black Title Card
        title_img = Image.new("RGB", (width, height), (8, 8, 8))
        draw = ImageDraw.Draw(title_img)
        title_text = story.get("project_title", "Untitled")
        ep_text = f"= {story.get('episode_label', 'Episode 1')} ="
        font_candidates = [
            "C:/Windows/Fonts/georgia.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
        ]
        font_lg = font_sm = None
        for fp in font_candidates:
            if Path(fp).exists():
                font_lg = ImageFont.truetype(fp, max(38, width // 26))
                font_sm = ImageFont.truetype(fp, max(24, width // 42))
                break
        if font_lg is None:
            font_lg = ImageFont.load_default()
            font_sm = ImageFont.load_default()

        tb = draw.textbbox((0, 0), title_text, font=font_lg)
        draw.text(((width - (tb[2] - tb[0])) // 2, int(height * 0.42)), title_text, fill=(242, 236, 224), font=font_lg)
        eb = draw.textbbox((0, 0), ep_text, font=font_sm)
        draw.text(((width - (eb[2] - eb[0])) // 2, int(height * 0.54)), ep_text, fill=(205, 195, 175), font=font_sm)
        title_png = work_dir / "title_card.png"
        title_img.save(title_png)

        title_clip = work_dir / "000_title.mp4"
        run_ffmpeg([
            "ffmpeg", "-y", "-loop", "1", "-t", str(title_dur), "-i", str(title_png),
            "-vf", f"fade=t=in:st=0:d=0.6,fps={fps},format=yuv420p",
            "-c:v", "libx264", "-preset", "veryfast" if fast else "fast", "-crf", "20", str(title_clip)
        ], "Render Title Card")

        # 2. Parallel Multi-Core Shot Rendering
        print(f"[PARALLEL] Rendering {len(story['shots'])} shots with workers={workers}, fast={fast}...")
        rendered_map: dict[int, Path] = {0: title_clip}
        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            futures = [
                pool.submit(
                    render_single_shot, idx, shot, assets_dir, work_dir, paper_path,
                    width, height, fps, fast
                )
                for idx, shot in enumerate(story["shots"], start=1)
            ]
            for fut in as_completed(futures):
                idx, clip_path, _ = fut.result()
                rendered_map[idx] = clip_path

        shot_clips = [rendered_map[i] for i in range(len(shot_durations))]

        # 3. Chapter Chunking Stitch (safe for 60+ shots / 10+ minute videos)
        enc_preset = "veryfast" if fast else "fast"
        if len(shot_clips) <= chunk_size:
            stitch_chunk(shot_clips, shot_durations, xfade_dur, merged_video, enc_preset)
        else:
            chunk_files = []
            for c_idx, start_i in enumerate(range(0, len(shot_clips), chunk_size)):
                sub_clips = shot_clips[start_i:start_i + chunk_size]
                sub_durs = shot_durations[start_i:start_i + chunk_size]
                c_out = work_dir / f"chunk_{c_idx:02d}.mp4"
                stitch_chunk(sub_clips, sub_durs, xfade_dur, c_out, enc_preset)
                chunk_files.append(c_out)

            concat_txt = work_dir / "chunks_concat.txt"
            concat_txt.write_text(
                "\n".join(f"file '{p.resolve().as_posix()}'" for p in chunk_files) + "\n",
                encoding="utf-8"
            )
            run_ffmpeg([
                "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
                "-c", "copy", str(merged_video)
            ], f"Concat {len(chunk_files)} chapters into master video")

        total_duration = probe_duration(merged_video)

    # 4. PlayRes-aware ASS Subtitles + Scalable Master VO + Optional BGM
    bgm_path_str = story.get("audio", {}).get("bgm_path", "")
    bgm_file = Path(bgm_path_str) if bgm_path_str else None
    has_bgm = bgm_file is not None and bgm_file.exists()

    master_vo = build_master_vo_audio(story, assets_dir, shot_starts, total_duration, work_dir)

    cmd = ["ffmpeg", "-y", "-i", str(merged_video)]
    if subtitle_style == "none":
        fc_parts = ["[0:v]null[vsub]"]
    else:
        ass_path = build_subtitles_ass(story, plat, shot_starts, work_dir / "subtitles.ass", sub_style_mode=subtitle_style)
        ass_escaped = str(ass_path.resolve()).replace("\\", "/").replace(":", "\\:")
        fc_parts = [f"[0:v]ass='{ass_escaped}'[vsub]"]

    final_preset = "fast" if fast else "medium"
    if not has_bgm and master_vo is None:
        cmd.extend(["-f", "lavfi", "-t", f"{total_duration:.2f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000"])
        cmd.extend([
            "-filter_complex", ";".join(fc_parts),
            "-map", "[vsub]", "-map", "1:a",
            "-c:v", "libx264", "-preset", final_preset, "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
            str(out_mp4)
        ])
    elif master_vo is not None and not has_bgm:
        cmd.extend(["-i", str(master_vo)])
        cmd.extend([
            "-filter_complex", ";".join(fc_parts),
            "-map", "[vsub]", "-map", "1:a",
            "-c:v", "libx264", "-preset", final_preset, "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-t", f"{total_duration:.2f}", "-movflags", "+faststart",
            str(out_mp4)
        ])
    elif has_bgm and master_vo is None:
        bgm_vol = story.get("audio", {}).get("bgm_volume_db", -16)
        cmd.extend(["-stream_loop", "-1", "-t", f"{total_duration:.2f}", "-i", str(bgm_file)])
        fc_parts.append(f"[1:a]volume={bgm_vol}dB[aout]")
        cmd.extend([
            "-filter_complex", ";".join(fc_parts),
            "-map", "[vsub]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", final_preset, "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-t", f"{total_duration:.2f}", "-movflags", "+faststart",
            str(out_mp4)
        ])
    else:
        bgm_vol = story.get("audio", {}).get("bgm_volume_db", -16)
        cmd.extend(["-i", str(master_vo), "-stream_loop", "-1", "-t", f"{total_duration:.2f}", "-i", str(bgm_file)])
        fc_parts.append(f"[2:a]volume={bgm_vol}dB[bgm]")
        fc_parts.append("[1:a][bgm]amix=inputs=2:duration=first:dropout_transition=2[aout]")
        cmd.extend([
            "-filter_complex", ";".join(fc_parts),
            "-map", "[vsub]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", final_preset, "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-t", f"{total_duration:.2f}", "-movflags", "+faststart",
            str(out_mp4)
        ])

    run_ffmpeg(cmd, "Burn subtitles, mix audio, and export final MP4")
    print(f"\n[DONE] Final video rendered: {out_mp4}")
    return out_mp4


def main():
    parser = argparse.ArgumentParser(description="Render YaxStudio 2.5D Ink-Wash video (Shorts to 10+ min Long-Form).")
    parser.add_argument("--storyboard", default=str(ROOT / "project" / "storyboard.json"))
    parser.add_argument("--assets", default=str(ROOT / "assets"))
    parser.add_argument("--out", default=str(ROOT / "output" / "final_shuimo.mp4"))
    parser.add_argument("--demo", action="store_true", help="Auto-generate demo ink-wash artwork and render.")
    parser.add_argument("--reuse-video", action="store_true", help="Reuse cached merged_video.mp4 and only re-burn subtitles/audio.")
    parser.add_argument("--subtitle-style", default="box", choices=["box", "outline", "none"], help="Subtitle overlay style.")
    parser.add_argument("--workers", type=int, default=2, help="Parallel shot render workers (default 2, ideal for i3/laptop).")
    parser.add_argument("--chunk-size", type=int, default=10, help="Shots per chapter chunk for xfade stitching (default 10).")
    parser.add_argument("--fast", action="store_true", help="Use 1.25x zoompan oversampling and veryfast preset (~2.5x faster).")
    args = parser.parse_args()
    render_project(
        Path(args.storyboard), Path(args.assets), Path(args.out),
        demo=args.demo, reuse_video=args.reuse_video, subtitle_style=args.subtitle_style,
        workers=args.workers, chunk_size=args.chunk_size, fast=args.fast,
    )


if __name__ == "__main__":
    main()
