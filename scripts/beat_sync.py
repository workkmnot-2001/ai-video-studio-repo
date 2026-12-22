"""Analyze music beats and onsets using librosa for beat-synced video cuts and motion graphics."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path


AUDIO_NATIVE_EXTS = {".wav", ".flac", ".ogg", ".aiff", ".aif"}


def load_audio_mono(inp: Path, sr: int):
    import librosa

    if inp.suffix.lower() in AUDIO_NATIVE_EXTS:
        return librosa.load(str(inp), sr=sr, mono=True)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        tmp_wav = Path(tf.name)
    try:
        subprocess.check_call([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(inp), "-vn", "-ac", "1", "-ar", str(sr), str(tmp_wav),
        ])
        return librosa.load(str(tmp_wav), sr=sr, mono=True)
    finally:
        tmp_wav.unlink(missing_ok=True)


def main() -> int:
    import librosa

    parser = argparse.ArgumentParser(description="Extract BPM, beat timestamps, and onsets -> beat_plan.json")
    parser.add_argument("input", type=Path, help="Input audio/video file")
    parser.add_argument("--out", type=Path, default=None, help="Output JSON path")
    parser.add_argument("--sr", type=int, default=22050)
    args = parser.parse_args()

    inp = args.input.resolve()
    if not inp.exists():
        print(f"ERROR: Input not found: {inp}", file=sys.stderr)
        return 1

    y, sr = load_audio_mono(inp, args.sr)
    duration = float(librosa.get_duration(y=y, sr=sr))
    tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr)
    bpm = float(tempo[0]) if hasattr(tempo, "__len__") else float(tempo)
    beat_times = [round(float(t), 3) for t in librosa.frames_to_time(beat_frames, sr=sr)]
    onset_frames = librosa.onset.onset_detect(y=y, sr=sr)
    onset_times = [round(float(t), 3) for t in librosa.frames_to_time(onset_frames, sr=sr)]

    out_path = args.out or inp.with_name(f"{inp.stem}.beat_plan.json")
    payload = {
        "source": str(inp),
        "duration": round(duration, 3),
        "bpm": round(bpm, 2),
        "beat_count": len(beat_times),
        "beats": beat_times,
        "onsets": onset_times,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved beat plan: {out_path} (BPM={bpm:.1f}, {len(beat_times)} beats, {len(onset_times)} onsets)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
