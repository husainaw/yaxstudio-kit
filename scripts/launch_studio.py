#!/usr/bin/env python3
"""Launch or reuse YaxStudio Local Web Studio for the active workspace."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path


def is_server_alive(port: int = 8000) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=1.5) as resp:
            return resp.status == 200
    except Exception:
        return False


def main() -> int:
    ap = argparse.ArgumentParser(description="Start YaxStudio Web GUI if needed and open it.")
    ap.add_argument("--workspace", default=".", help="Workspace path containing backend/main.py")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--no-open", action="store_true", help="Start server without opening browser")
    args = ap.parse_args()

    ws = Path(args.workspace).resolve()
    if is_server_alive(args.port):
        print(f"[STUDIO] Already running at http://127.0.0.1:{args.port}", flush=True)
    else:
        backend_entry = ws / "backend" / "main.py"
        if not backend_entry.exists():
            print(f"[STUDIO] No backend/main.py in {ws}; skipping web GUI launch.", flush=True)
            return 0

        creationflags = 0
        if os.name == "nt":
            creationflags = (
                getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
                | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
                | getattr(subprocess, "CREATE_BREAKAWAY_FROM_JOB", 0x01000000)
            )
        log_dir = ws / ".studio_logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = open(log_dir / "uvicorn.log", "ab")
        popen_kwargs = dict(
            cwd=str(ws),
            stdin=subprocess.DEVNULL,
            stdout=log_file,
            stderr=log_file,
            close_fds=True,
        )
        try:
            subprocess.Popen(
                [sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", str(args.port)],
                creationflags=creationflags,
                **popen_kwargs,
            )
        except OSError:
            fallback_flags = getattr(subprocess, "DETACHED_PROCESS", 0x00000008) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
            subprocess.Popen(
                [sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", str(args.port)],
                creationflags=fallback_flags,
                **popen_kwargs,
            )
        for _ in range(20):
            if is_server_alive(args.port):
                break
            time.sleep(0.35)
        if is_server_alive(args.port):
            print(f"[STUDIO] Started Web GUI at http://127.0.0.1:{args.port} (workspace={ws})", flush=True)
        else:
            print(f"[STUDIO] Server starting in background at http://127.0.0.1:{args.port} (check .studio_logs/uvicorn.log)", flush=True)

    if not args.no_open:
        url = f"http://127.0.0.1:{args.port}"
        try:
            if os.name == "nt":
                os.startfile(url)
            else:
                webbrowser.open(url)
        except Exception:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
