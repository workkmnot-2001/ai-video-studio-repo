#!/usr/bin/env python3
"""Automated Real-Frame QC tool for AI Video Studio.

Extracts 2 fps 5x2 contact sheets across the full video, captures full-res PNGs at
optional key timestamps, probes video/audio streams via ffprobe, checks loudness via
volumedetect, and writes a structured qc_report.json.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
from pathlib import Path


def probe_media(video_path: Path) -> dict:
    raw = subprocess.check_output(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration,size,bit_rate",
            "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels",
            "-of", "json",
            str(video_path),
        ],
        text=True,
    )
    data = json.loads(raw)
    v = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    a = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)
    fmt = data.get("format", {})
    return {
        "duration": round(float(fmt.get("duration", 0.0)), 3),
        "size_bytes": int(fmt.get("size", video_path.stat().st_size)),
        "bit_rate": int(fmt.get("bit_rate", 0)) if fmt.get("bit_rate") else 0,
        "video": {
            "codec": v.get("codec_name", ""),
            "width": v.get("width", 0),
            "height": v.get("height", 0),
            "r_frame_rate": v.get("r_frame_rate", ""),
        },
        "audio": {
            "codec": a.get("codec_name", ""),
            "sample_rate": int(a.get("sample_rate", 0)) if a.get("sample_rate") else 0,
            "channels": a.get("channels", 0),
        } if a else None,
    }


def detect_volume(video_path: Path) -> dict | None:
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(video_path), "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    mean_m = re.search(r"mean_volume:\s*([-\d.]+)\s*dB", p.stderr)
    max_m = re.search(r"max_volume:\s*([-\d.]+)\s*dB", p.stderr)
    if not mean_m and not max_m:
        return None
    return {
        "mean_volume_db": float(mean_m.group(1)) if mean_m else None,
        "max_volume_db": float(max_m.group(1)) if max_m else None,
        "clipping_risk": (float(max_m.group(1)) > -0.3) if max_m else False,
    }


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Extract 2fps contact sheets, key frames, and ffprobe/audio QC report")
    parser.add_argument("video", type=Path, help="Input rendered MP4/MOV video")
    parser.add_argument("--out-dir", type=Path, default=None, help="Output QC directory (default: <video_dir>/qc_<stem>)")
    parser.add_argument("--fps", type=float, default=2.0, help="Contact-sheet sampling fps (default: 2.0)")
    parser.add_argument("--timestamps", default="", help="Comma-separated seconds for full-res PNGs (e.g. 0.5,3.18,6.10)")
    args = parser.parse_args()

    video_path = args.video.resolve()
    if not video_path.is_file():
        print(json.dumps({"ok": False, "error": f"Video not found: {video_path}"}))
        return 1

    out_dir = (args.out_dir or (video_path.parent / f"qc_{video_path.stem}")).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    meta = probe_media(video_path)
    dur = meta["duration"]
    w, h = meta["video"]["width"], meta["video"]["height"]
    is_vertical = h > w
    tile_w, tile_h = (270, 480) if is_vertical else (480, 270)

    # 10 frames per 5x2 sheet => chunk_dur seconds per sheet
    chunk_dur = 10.0 / max(0.25, args.fps)
    num_sheets = max(1, min(12, math.ceil(dur / chunk_dur)))
    sheets: list[str] = []
    for idx in range(num_sheets):
        start_s = idx * chunk_dur
        if start_s >= dur:
            break
        sheet_path = out_dir / f"sheet_{idx + 1:02d}_{start_s:.1f}s.jpg"
        vf = f"fps={args.fps},scale={tile_w}:{tile_h}:force_original_aspect_ratio=decrease,pad={tile_w}:{tile_h}:(ow-iw)/2:(oh-ih)/2,tile=5x2"
        subprocess.check_call(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{start_s:.3f}", "-t", f"{chunk_dur:.3f}", "-i", str(video_path), "-vf", vf, "-frames:v", "1", "-q:v", "3", str(sheet_path)]
        )
        if sheet_path.is_file():
            sheets.append(str(sheet_path))

    key_frames: list[dict] = []
    if args.timestamps.strip():
        for i, raw_t in enumerate(args.timestamps.split(","), start=1):
            t_str = raw_t.strip()
            if not t_str:
                continue
            t_val = max(0.0, min(dur - 0.02, float(t_str)))
            kf_path = out_dir / f"key_{i:02d}_{t_val:.2f}s.png"
            subprocess.check_call(
                ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{t_val:.3f}", "-i", str(video_path), "-frames:v", "1", str(kf_path)]
            )
            key_frames.append({"timestamp_s": round(t_val, 3), "file": str(kf_path)})

    vol = detect_volume(video_path) if meta["audio"] else None
    report = {
        "ok": True,
        "video": str(video_path),
        "out_dir": str(out_dir),
        "orientation": "vertical" if is_vertical else "landscape",
        **meta,
        "volume": vol,
        "contact_sheets": sheets,
        "key_frames": key_frames,
    }
    report_path = out_dir / "qc_report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
