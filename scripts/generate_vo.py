#!/usr/bin/env python3
"""
Shuimo 2.5D Studio (YaxStudio) - Free Neural Voice-Over Generator (edge-tts)
Supports 10 curated voices (Indonesian Native + MultilingualNeural capable of Indonesian
+ English + Mandarin) with automatic shot duration syncing. Zero API cost.
"""

import argparse
import asyncio
import json
import subprocess
from pathlib import Path

import edge_tts

ROOT = Path(__file__).resolve().parent.parent

VOICE_PRESETS = {
    "id_male_epic": {
        "voice": "id-ID-ArdiNeural",
        "rate": "-8%",
        "pitch": "-6Hz",
        "label": "Indonesia Pria Bariton Epik (Rekomendasi Shuimo)",
    },
    "id_male_doc": {
        "voice": "id-ID-ArdiNeural",
        "rate": "-3%",
        "pitch": "-3Hz",
        "label": "Indonesia Pria Dokumenter Tenang (YouTube 10 Menit)",
    },
    "id_male_fast": {
        "voice": "id-ID-ArdiNeural",
        "rate": "+7%",
        "pitch": "+1Hz",
        "label": "Indonesia Pria Energik & Cepat (Shorts/Explainer)",
    },
    "id_female_calm": {
        "voice": "id-ID-GadisNeural",
        "rate": "-6%",
        "pitch": "-2Hz",
        "label": "Indonesia Wanita Tenang / Puitis",
    },
    "multi_andrew": {
        "voice": "en-US-AndrewMultilingualNeural",
        "rate": "-5%",
        "pitch": "-4Hz",
        "label": "Multilingual Pria Hangat & Berwibawa (Bisa Bahasa Indonesia)",
    },
    "multi_brian": {
        "voice": "en-US-BrianMultilingualNeural",
        "rate": "-2%",
        "pitch": "-2Hz",
        "label": "Multilingual Pria Kasual & Tulus (Bisa Bahasa Indonesia)",
    },
    "multi_ava": {
        "voice": "en-US-AvaMultilingualNeural",
        "rate": "-4%",
        "pitch": "-1Hz",
        "label": "Multilingual Wanita Ekspresif & Lembut (Bisa Bahasa Indonesia)",
    },
    "multi_emma": {
        "voice": "en-US-EmmaMultilingualNeural",
        "rate": "+0%",
        "pitch": "+0Hz",
        "label": "Multilingual Wanita Jernih & Conversational (Bisa Bahasa Indonesia)",
    },
    "en_male_epic": {
        "voice": "en-US-AndrewMultilingualNeural",
        "rate": "-8%",
        "pitch": "-6Hz",
        "label": "English Deep Cinematic Narrator",
    },
    "zh_male_epic": {
        "voice": "zh-CN-YunxiNeural",
        "rate": "-8%",
        "pitch": "-4Hz",
        "label": "Mandarin Storytelling Narrator (Guofeng)",
    },
}


def get_audio_duration(path: Path) -> float:
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return float(out)


async def synth_shot(text: str, voice: str, rate: str, pitch: str, out_mp3: Path) -> None:
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
    await communicate.save(str(out_mp3))


async def generate_all_vo(storyboard_path: Path, assets_dir: Path, preset_key: str, sync_duration: bool) -> None:
    if preset_key not in VOICE_PRESETS:
        raise ValueError(f"Unknown voice preset '{preset_key}'. Choices: {list(VOICE_PRESETS.keys())}")

    preset = VOICE_PRESETS[preset_key]
    story = json.loads(storyboard_path.read_text(encoding="utf-8"))
    audio_dir = assets_dir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)

    print(f"[VO] Using preset: {preset_key} ({preset['label']})")
    updated = False

    for shot in story["shots"]:
        sid = shot["id"]
        text = shot.get("vo_text", "").strip()
        if not text:
            continue
        out_mp3 = audio_dir / f"{sid}.mp3"
        await synth_shot(text, preset["voice"], preset["rate"], preset["pitch"], out_mp3)
        dur = get_audio_duration(out_mp3)
        print(f"  [OK] {sid}.mp3 ({dur:.2f}s) -> {out_mp3}")

        if sync_duration:
            recommended = round(max(float(shot["duration"]), dur + 1.4), 1)
            if recommended > float(shot["duration"]):
                shot["duration"] = recommended
                updated = True

    if sync_duration and updated:
        storyboard_path.write_text(json.dumps(story, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"[SYNC] Updated shot durations in {storyboard_path} to fit VO timing cleanly.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate free neural VO per shot using edge-tts.")
    parser.add_argument("--storyboard", default=str(ROOT / "project" / "storyboard.json"))
    parser.add_argument("--assets", default=str(ROOT / "assets"))
    parser.add_argument("--voice", default="id_male_epic", choices=list(VOICE_PRESETS.keys()))
    parser.add_argument("--no-sync", action="store_true", help="Do not auto-expand shot durations to fit VO.")
    parser.add_argument("--list-presets", action="store_true", help="List all available voice presets and exit.")
    args = parser.parse_args()

    if args.list_presets:
        for idx, (k, v) in enumerate(VOICE_PRESETS.items(), start=1):
            print(f"{idx:2d}. {k:15s} | {v['label']} ({v['voice']})")
        return

    asyncio.run(generate_all_vo(
        Path(args.storyboard),
        Path(args.assets),
        args.voice,
        sync_duration=not args.no_sync,
    ))


if __name__ == "__main__":
    main()
