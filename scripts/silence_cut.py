"""Detect silences with FFmpeg and output a reusable cut_plan.json (and optional auto-cut MP4)."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path


SILENCE_START_RE = re.compile(r"silence_start:\s*([0-9.]+)")
SILENCE_END_RE = re.compile(r"silence_end:\s*([0-9.]+)")


def probe_duration(input_path: Path) -> float:
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(input_path),
    ]
    out = subprocess.check_output(cmd, text=True, encoding="utf-8", errors="replace").strip()
    return float(out)


def has_nvenc() -> bool:
    try:
        out = subprocess.check_output(["ffmpeg", "-hide_banner", "-encoders"], text=True, errors="replace")
        return "h264_nvenc" in out
    except Exception:
        return False


def detect_silences(input_path: Path, noise_db: float, min_silence: float) -> list[tuple[float, float]]:
    cmd = [
        "ffmpeg", "-hide_banner", "-i", str(input_path),
        "-af", f"silencedetect=noise={noise_db}dB:d={min_silence}",
        "-f", "null", "-",
    ]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    silences: list[tuple[float, float]] = []
    cur_start: float | None = None
    for line in proc.stderr.splitlines():
        m_start = SILENCE_START_RE.search(line)
        if m_start:
            cur_start = float(m_start.group(1))
            continue
        m_end = SILENCE_END_RE.search(line)
        if m_end and cur_start is not None:
            silences.append((cur_start, float(m_end.group(1))))
            cur_start = None
    return silences


def build_keep_segments(
    duration: float,
    silences: list[tuple[float, float]],
    pad_before: float,
    pad_after: float,
    min_keep: float,
) -> list[dict[str, float]]:
    raw_keep: list[list[float]] = []
    cursor = 0.0
    for s_start, s_end in silences:
        seg_start = max(0.0, cursor)
        seg_end = min(duration, s_start + pad_after)
        if seg_end - seg_start >= min_keep:
            raw_keep.append([seg_start, seg_end])
        cursor = max(cursor, s_end - pad_before)
    if duration - cursor >= min_keep:
        raw_keep.append([cursor, duration])

    # Merge overlapping/adjacent segments
    merged: list[list[float]] = []
    for start, end in raw_keep:
        if not merged or start > merged[-1][1]:
            merged.append([start, end])
        else:
            merged[-1][1] = max(merged[-1][1], end)

    return [{"start": round(s, 3), "end": round(e, 3)} for s, e in merged]


def render_mp4(input_path: Path, segments: list[dict[str, float]], out_mp4: Path, encoder: str) -> None:
    if not segments:
        raise ValueError("No keep segments to render.")

    if encoder == "auto":
        encoder = "h264_nvenc" if has_nvenc() else "libx264"

    # Build a trim+concat filter_complex script file (avoids Windows command-line length limits)
    v_parts = []
    a_parts = []
    concat_inputs = []
    for i, seg in enumerate(segments):
        s, e = seg["start"], seg["end"]
        v_parts.append(f"[0:v]trim=start={s}:end={e},setpts=PTS-STARTPTS[v{i}]")
        a_parts.append(f"[0:a]atrim=start={s}:end={e},asetpts=PTS-STARTPTS[a{i}]")
        concat_inputs.append(f"[v{i}][a{i}]")

    filter_graph = ";\n".join(v_parts + a_parts) + f";\n{''.join(concat_inputs)}concat=n={len(segments)}:v=1:a=1[vout][aout]"

    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as tf:
        tf.write(filter_graph)
        filter_script = Path(tf.name)

    try:
        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-i", str(input_path),
            "-/filter_complex", str(filter_script),
            "-map", "[vout]", "-map", "[aout]",
            "-c:v", encoder,
        ]
        if encoder == "h264_nvenc":
            cmd += ["-preset", "p4", "-cq", "20"]
        else:
            cmd += ["-preset", "fast", "-crf", "20"]
        cmd += ["-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out_mp4)]
        subprocess.check_call(cmd)
    finally:
        filter_script.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="FFmpeg silence detection -> cut_plan.json (+ optional MP4 auto-cut)")
    parser.add_argument("input", type=Path, help="Input video/audio file")
    parser.add_argument("--plan", type=Path, default=None, help="Output JSON cut plan path")
    parser.add_argument("--noise-db", type=float, default=-32.0, help="Silence threshold in dB (default: -32)")
    parser.add_argument("--min-silence", type=float, default=0.5, help="Minimum silence duration in sec (default: 0.5)")
    parser.add_argument("--pad-before", type=float, default=0.10, help="Keep padding before speech resumes (sec)")
    parser.add_argument("--pad-after", type=float, default=0.12, help="Keep padding after speech stops (sec)")
    parser.add_argument("--min-keep", type=float, default=0.20, help="Minimum kept clip duration (sec)")
    parser.add_argument("--render-mp4", type=Path, default=None, help="Optional output MP4 for auto-cut")
    parser.add_argument("--encoder", choices=["auto", "h264_nvenc", "libx264"], default="auto")
    args = parser.parse_args()

    inp = args.input.resolve()
    if not inp.exists():
        print(f"ERROR: Input not found: {inp}", file=sys.stderr)
        return 1

    duration = probe_duration(inp)
    silences = detect_silences(inp, args.noise_db, args.min_silence)
    keep = build_keep_segments(duration, silences, args.pad_before, args.pad_after, args.min_keep)

    plan_path = args.plan or inp.with_name(f"{inp.stem}.cut_plan.json")
    kept_total = round(sum(s["end"] - s["start"] for s in keep), 3)
    plan = {
        "source": str(inp),
        "duration": round(duration, 3),
        "kept_duration": kept_total,
        "removed_duration": round(max(0.0, duration - kept_total), 3),
        "params": {
            "noise_db": args.noise_db,
            "min_silence": args.min_silence,
            "pad_before": args.pad_before,
            "pad_after": args.pad_after,
            "min_keep": args.min_keep,
        },
        "keep_segments": keep,
        "raw_silences": [{"start": round(s, 3), "end": round(e, 3)} for s, e in silences],
    }
    plan_path.parent.mkdir(parents=True, exist_ok=True)
    plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved cut plan: {plan_path} ({len(keep)} kept segments, {kept_total:.2f}s / {duration:.2f}s)")

    if args.render_mp4:
        render_mp4(inp, keep, args.render_mp4.resolve(), args.encoder)
        print(f"Rendered auto-cut MP4: {args.render_mp4.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
