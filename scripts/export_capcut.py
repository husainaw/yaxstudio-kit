#!/usr/bin/env python3
"""
Shuimo 2.5D Studio - CapCut Desktop Draft Exporter
Generates a CapCut-compatible draft folder (draft_content.json & draft_meta_info.json)
containing timed visual tracks, VO audio placeholders, and subtitle segments so you can
fine-tune Ink-Bleed overlays or export directly in CapCut Desktop (or connect via custom MCP).
"""

import argparse
import json
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
US = 1_000_000  # CapCut uses microseconds


def load_json(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def export_capcut_draft(storyboard_path: Path, assets_dir: Path, draft_dir: Path) -> Path:
    presets = load_json(ROOT / "config" / "presets.json")
    story = load_json(storyboard_path)
    plat = presets["platforms"][story.get("platform", "youtube_16_9")]

    draft_dir.mkdir(parents=True, exist_ok=True)
    draft_id = str(uuid.uuid4()).upper()
    now_us = int(time.time() * US)

    videos_mat = []
    texts_mat = []
    video_segments = []
    text_segments = []

    cursor_us = 0
    for shot in story["shots"]:
        sid = shot["id"]
        dur_us = int(float(shot["duration"]) * US)
        mat_id = str(uuid.uuid4()).upper()
        txt_id = str(uuid.uuid4()).upper()

        clip_path = assets_dir / "clips" / f"{sid}.mp4"
        img_path = assets_dir / "images" / f"{sid}.png"
        media_path = clip_path if clip_path.exists() else img_path
        media_type = "video" if clip_path.exists() else "photo"

        videos_mat.append({
            "id": mat_id,
            "type": media_type,
            "path": str(media_path.resolve()),
            "duration": dur_us,
            "width": plat["width"],
            "height": plat["height"],
            "material_name": media_path.name,
        })

        video_segments.append({
            "id": str(uuid.uuid4()).upper(),
            "material_id": mat_id,
            "target_timerange": {"start": cursor_us, "duration": dur_us},
            "source_timerange": {"start": 0, "duration": dur_us},
            "speed": 1.0,
            "volume": 1.0,
        })

        texts_mat.append({
            "id": txt_id,
            "type": "subtitle",
            "content": json.dumps({"text": shot["vo_text"]}, ensure_ascii=False),
        })

        text_segments.append({
            "id": str(uuid.uuid4()).upper(),
            "material_id": txt_id,
            "target_timerange": {"start": cursor_us + int(0.3 * US), "duration": max(US, dur_us - int(0.6 * US))},
        })

        cursor_us += dur_us

    draft_content = {
        "id": draft_id,
        "version": 360000,
        "canvas_config": {"width": plat["width"], "height": plat["height"], "ratio": "original"},
        "fps": plat["fps"],
        "duration": cursor_us,
        "materials": {
            "videos": videos_mat,
            "audios": [],
            "texts": texts_mat,
        },
        "tracks": [
            {"id": str(uuid.uuid4()).upper(), "type": "video", "segments": video_segments},
            {"id": str(uuid.uuid4()).upper(), "type": "text", "segments": text_segments},
        ],
    }

    draft_meta = {
        "draft_id": draft_id,
        "draft_name": story["project_title"],
        "tm_draft_create": now_us,
        "tm_draft_modified": now_us,
        "draft_fold_path": str(draft_dir.resolve()),
        "draft_root_path": str(draft_dir.parent.resolve()),
    }

    (draft_dir / "draft_content.json").write_text(json.dumps(draft_content, indent=2, ensure_ascii=False), encoding="utf-8")
    (draft_dir / "draft_meta_info.json").write_text(json.dumps(draft_meta, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"[OK] CapCut Draft exported to: {draft_dir}")
    print("     Salin folder ini ke direktori CapCut Drafts Anda (umumnya: %LOCALAPPDATA%\\CapCut\\User Data\\Projects\\com.lveditor.draft\\)")
    return draft_dir


def main():
    parser = argparse.ArgumentParser(description="Export storyboard to CapCut Desktop Draft.")
    parser.add_argument("--storyboard", default=str(ROOT / "project" / "storyboard.json"))
    parser.add_argument("--assets", default=str(ROOT / "assets"))
    parser.add_argument("--out", default=str(ROOT / "output" / "capcut_draft"))
    args = parser.parse_args()
    export_capcut_draft(Path(args.storyboard), Path(args.assets), Path(args.out))


if __name__ == "__main__":
    main()
