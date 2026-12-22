"""Offline Thai/English speech transcription with word timestamps using faster-whisper (CUDA auto-detect + CPU fallback)."""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import site
import subprocess
import sys
import tempfile
from pathlib import Path


def load_audio_16k(inp: Path):
    """Decode any media file to 16kHz mono float32 numpy array via FFmpeg (avoids PyAV version mismatches)."""
    import numpy as np
    import soundfile as sf

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        tmp_wav = Path(tf.name)
    try:
        subprocess.check_call([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(inp), "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(tmp_wav),
        ])
        audio, _ = sf.read(str(tmp_wav), dtype="float32")
        return np.asarray(audio, dtype=np.float32)
    finally:
        tmp_wav.unlink(missing_ok=True)


def register_nvidia_dll_dirs() -> None:
    """Expose pip-installed nvidia-cublas-cu12 / nvidia-cudnn-cu12 DLLs on Windows."""
    if os.name != "nt":
        return
    roots = list(site.getsitepackages()) + [site.getusersitepackages()]
    for root in roots:
        nvidia_dir = Path(root) / "nvidia"
        if not nvidia_dir.is_dir():
            continue
        for bin_dir in nvidia_dir.glob("*/bin"):
            os.environ["PATH"] = f"{bin_dir};{os.environ.get('PATH', '')}"
            try:
                os.add_dll_directory(str(bin_dir))
            except Exception:
                pass


def cuda_runtime_available() -> bool:
    """Return True only if a CUDA device exists and required cuBLAS/cuDNN DLLs load cleanly."""
    import ctranslate2

    try:
        if ctranslate2.get_cuda_device_count() <= 0:
            return False
    except Exception:
        return False
    if os.name == "nt":
        for dll in ("cublas64_12.dll", "cudnn_ops64_9.dll"):
            try:
                ctypes.WinDLL(dll)
            except OSError:
                return False
    return True


def fmt_srt_time(seconds: float) -> str:
    ms = max(0, int(round(seconds * 1000)))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(segments: list[dict], srt_path: Path) -> None:
    lines: list[str] = []
    for idx, seg in enumerate(segments, start=1):
        lines.append(str(idx))
        lines.append(f"{fmt_srt_time(seg['start'])} --> {fmt_srt_time(seg['end'])}")
        lines.append(seg["text"].strip())
        lines.append("")
    srt_path.parent.mkdir(parents=True, exist_ok=True)
    srt_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    register_nvidia_dll_dirs()
    from faster_whisper import WhisperModel

    parser = argparse.ArgumentParser(description="Transcribe audio/video with faster-whisper -> SRT + word-level JSON")
    parser.add_argument("input", type=Path, help="Input media file")
    parser.add_argument("--model", default="large-v3-turbo", help="Whisper model (default: large-v3-turbo)")
    parser.add_argument("--language", default="th", help="Language code (e.g. th, en, or auto)")
    parser.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"], help="Compute device (default: auto)")
    parser.add_argument("--compute-type", default=None, help="Compute type (default: int8_float16 on CUDA, int8 on CPU)")
    parser.add_argument("--out-dir", type=Path, default=None, help="Output directory (defaults to input parent)")
    parser.add_argument("--no-vad", action="store_true", help="Disable Silero VAD filter")
    args = parser.parse_args()

    inp = args.input.resolve()
    if not inp.exists():
        print(f"ERROR: Input not found: {inp}", file=sys.stderr)
        return 1

    out_dir = (args.out_dir or inp.parent).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    device = args.device
    if device == "auto":
        device = "cuda" if cuda_runtime_available() else "cpu"

    compute_type = args.compute_type or ("int8_float16" if device == "cuda" else "int8")
    try:
        model = WhisperModel(args.model, device=device, compute_type=compute_type)
    except Exception as exc:
        if device == "cuda" and args.device == "auto":
            print(f"INFO: CUDA init unavailable ({exc}); using CPU int8.", file=sys.stderr)
            device = "cpu"
            compute_type = "int8"
            model = WhisperModel(args.model, device=device, compute_type=compute_type)
        else:
            raise

    lang = None if args.language == "auto" else args.language
    audio_16k = load_audio_16k(inp)
    raw_segments, info = model.transcribe(
        audio_16k,
        language=lang,
        word_timestamps=True,
        vad_filter=not args.no_vad,
        beam_size=5,
    )

    segments: list[dict] = []
    words_flat: list[dict] = []
    for seg in raw_segments:
        w_list = [
            {
                "word": w.word.strip(),
                "start": round(w.start, 3),
                "end": round(w.end, 3),
                "probability": round(w.probability, 3),
            }
            for w in (seg.words or [])
        ]
        words_flat.extend(w_list)
        segments.append({
            "start": round(seg.start, 3),
            "end": round(seg.end, 3),
            "text": seg.text.strip(),
            "words": w_list,
        })

    json_path = out_dir / f"{inp.stem}.transcript.json"
    srt_path = out_dir / f"{inp.stem}.srt"
    payload = {
        "source": str(inp),
        "model": args.model,
        "device": device,
        "compute_type": compute_type,
        "language": info.language,
        "language_probability": round(info.language_probability, 3),
        "duration": round(info.duration, 3),
        "segments": segments,
        "words": words_flat,
    }
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    write_srt(segments, srt_path)
    print(f"Saved transcript: {json_path} ({device}/{compute_type}, lang={info.language})")
    print(f"Saved SRT:        {srt_path} ({len(segments)} segments, {len(words_flat)} words)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
