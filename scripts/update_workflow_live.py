#!/usr/bin/env python3
"""Push live workflow telemetry from /yaxstudio agent turns into projects/<slug>/workflow_live.json."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Update YaxStudio Web Studio live workflow tracker.")
    parser.add_argument("--project-dir", required=True, help="Path to projects/<slug>")
    parser.add_argument(
        "--stage",
        default="storyboard",
        choices=["intake", "storyboard", "vo_bgm", "visuals", "render", "launch"],
    )
    parser.add_argument("--focus", default="", help="Human-readable live status description.")
    parser.add_argument(
        "--mode",
        default="idle",
        help="Active visual mode: idle|ai_script|vo_bgm|google_flow|render|thumbnail|social_pack|qc",
    )
    parser.add_argument("--progress", type=int, default=0)
    parser.add_argument("--idle", action="store_true", help="Mark active=False (done/idle).")
    parser.add_argument(
        "--steps-json",
        default="",
        help="Optional JSON array of {title, status} matching checklist steps.",
    )
    args = parser.parse_args()

    pdir = Path(args.project_dir)
    pdir.mkdir(parents=True, exist_ok=True)
    live_path = pdir / "workflow_live.json"

    existing = {}
    if live_path.exists():
        try:
            existing = json.loads(live_path.read_text(encoding="utf-8-sig"))
        except Exception:
            existing = {}

    now_iso = datetime.now(timezone.utc).isoformat()
    active = not args.idle
    started_at = existing.get("started_at") if active and existing.get("active") else now_iso

    steps = existing.get("steps", [])
    if args.steps_json.strip():
        parsed = json.loads(args.steps_json)
        if isinstance(parsed, list):
            steps = parsed

    payload = {
        "active": active,
        "stage_id": args.stage,
        "focus": args.focus.strip() or existing.get("focus", ""),
        "mode": "idle" if not active else args.mode,
        "progress": max(0, min(100, args.progress)),
        "started_at": started_at if active else existing.get("started_at"),
        "updated_at": now_iso,
        "steps": steps,
    }
    live_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[LIVE] {pdir.name}: stage={args.stage} active={active} progress={payload['progress']}% | {payload['focus']}")


if __name__ == "__main__":
    main()
