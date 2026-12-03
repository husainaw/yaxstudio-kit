#!/usr/bin/env python3
"""
Syncs project/storyboard.json, config/presets.json, and assets/ into
remotion-engine/public/project_data/ so Remotion Studio & CLI can render directly.
"""

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "remotion-engine" / "public" / "project_data"


def sync_remotion(storyboard_path: Path, assets_dir: Path, subtitle_style: str = "outline") -> None:
    presets = json.loads((ROOT / "config" / "presets.json").read_text(encoding="utf-8"))
    story = json.loads(storyboard_path.read_text(encoding="utf-8"))
    plat = presets["platforms"][story.get("platform", "reels_tiktok_9_16")]

    PUB.mkdir(parents=True, exist_ok=True)
    media_dir = PUB / "media"
    if media_dir.exists():
        shutil.rmtree(media_dir)
    media_dir.mkdir(parents=True, exist_ok=True)

    shots_manifest = []
    for shot in story["shots"]:
        sid = shot["id"]
        media_rel = None
        media_type = "image"

        clip_src = assets_dir / "clips" / f"{sid}.mp4"
        img_jpg = assets_dir / "images" / f"{sid}.jpg"
        img_png = assets_dir / "images" / f"{sid}.png"

        if clip_src.exists():
            dst = media_dir / f"{sid}.mp4"
            shutil.copy2(clip_src, dst)
            media_rel = f"project_data/media/{sid}.mp4"
            media_type = "video"
        elif img_jpg.exists():
            dst = media_dir / f"{sid}.jpg"
            shutil.copy2(img_jpg, dst)
            media_rel = f"project_data/media/{sid}.jpg"
        elif img_png.exists():
            dst = media_dir / f"{sid}.png"
            shutil.copy2(img_png, dst)
            media_rel = f"project_data/media/{sid}.png"

        audio_rel = None
        for ext in (".mp3", ".wav", ".m4a"):
            cand = assets_dir / "audio" / f"{sid}{ext}"
            if cand.exists():
                dst_a = media_dir / f"{sid}{ext}"
                shutil.copy2(cand, dst_a)
                audio_rel = f"project_data/media/{sid}{ext}"
                break

        shots_manifest.append({
            "id": sid,
            "duration": float(shot["duration"]),
            "camera": shot.get("camera", "slow_dolly_in"),
            "accent_color": shot.get("accent_color", "warm gold"),
            "vo_text": shot.get("vo_text", ""),
            "media_src": media_rel,
            "media_type": media_type,
            "audio_src": audio_rel,
        })

    bgm_rel = None
    bgm_str = story.get("audio", {}).get("bgm_path", "")
    if bgm_str and Path(bgm_str).exists():
        bgm_src = Path(bgm_str)
        shutil.copy2(bgm_src, media_dir / bgm_src.name)
        bgm_rel = f"project_data/media/{bgm_src.name}"

    manifest = {
        "project_title": story.get("project_title", "YaxStudio Video"),
        "episode_label": story.get("episode_label", "Episode 1"),
        "width": plat["width"],
        "height": plat["height"],
        "fps": plat["fps"],
        "subtitle_style": subtitle_style,
        "subtitle_margin_v": plat["subtitle_margin_v"],
        "subtitle_font_size": plat["subtitle_font_size"],
        "title_duration": 2.2,
        "bgm_src": bgm_rel,
        "shots": shots_manifest,
    }

    out_json = ROOT / "remotion-engine" / "src" / "manifest.json"
    out_json.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[SYNC] Remotion manifest written: {out_json} ({len(shots_manifest)} shots, {plat['width']}x{plat['height']}@{plat['fps']}fps)")


if __name__ == "__main__":
    sync_remotion(ROOT / "project" / "storyboard.json", ROOT / "assets")
