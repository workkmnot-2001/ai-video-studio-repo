#!/usr/bin/env python3
"""Local audio mastering CLI for AI Video Studio (-14.0 LUFS, -1.5 dBTP, zero clipping).

Features:
  - Gentle voiceover cleanup (highpass 80 Hz, light presence EQ, smooth compression)
  - Optional BGM with automatic sidechain ducking beneath voiceover (lifts in pauses)
  - Repeatable millisecond-accurate SFX placement: --sfx path.wav@3.05 or path.wav@6.08:-12
  - Two-pass FFmpeg loudnorm mastering to target integrated LUFS & true peak
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
        text=True,
    ).strip()
    return float(out)


def parse_sfx_spec(spec: str) -> tuple[Path, float, float]:
    r"""Parse '<path>@<seconds>[:<gain_db>]' safely (handling Windows drive letters like C:\...)."""
    if "@" not in spec:
        raise ValueError(f"Invalid --sfx spec (expected path@seconds[:gain_db]): {spec}")
    path_str, rest = spec.rsplit("@", 1)
    if ":" in rest:
        sec_str, gain_str = rest.split(":", 1)
        gain_db = float(gain_str)
    else:
        sec_str = rest
        gain_db = -13.0
    p = Path(path_str).resolve()
    if not p.is_file():
        raise FileNotFoundError(f"SFX file not found: {p}")
    return p, max(0.0, float(sec_str)), gain_db


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Master voiceover + ducked BGM + SFX to -14 LUFS via FFmpeg")
    parser.add_argument("--vo", type=Path, required=True, help="Primary voiceover or dialogue audio/video file")
    parser.add_argument("--bgm", type=Path, default=None, help="Optional background music track")
    parser.add_argument("--bgm-db", type=float, default=-16.0, help="Pre-duck BGM gain in dB (default: -16.0)")
    parser.add_argument(
        "--sfx",
        action="append",
        default=[],
        help="Repeatable SFX spec: path@seconds or path@seconds:gain_db (e.g. click.wav@6.08:-12)",
    )
    parser.add_argument("--duration", type=float, default=None, help="Output duration in seconds (default: VO duration + 0.1s)")
    parser.add_argument("--target-lufs", type=float, default=-14.0, help="Target integrated loudness in LUFS (default: -14.0)")
    parser.add_argument("--target-tp", type=float, default=-1.5, help="Target true peak in dBTP (default: -1.5)")
    parser.add_argument("--sample-rate", type=int, default=48000, help="Output sample rate (default: 48000)")
    parser.add_argument("--denoise", action="store_true", help="Apply gentle FFT voice noise reduction (afftdn)")
    parser.add_argument("--stems-dir", type=Path, default=None, help="Optional directory to export separate VO/BGM/SFX stems")
    parser.add_argument("--out", type=Path, required=True, help="Output mastered WAV/MP3/M4A path")
    args = parser.parse_args()

    vo_path = args.vo.resolve()
    if not vo_path.is_file():
        print(json.dumps({"ok": False, "error": f"Voiceover not found: {vo_path}"}))
        return 1

    vo_dur = probe_duration(vo_path)
    total_dur = round(args.duration if args.duration is not None else (vo_dur + 0.10), 3)
    out_path = args.out.resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    inputs: list[str] = ["-i", str(vo_path)]
    filter_parts: list[str] = []
    mix_labels: list[str] = ["[vo_out]"]

    denoise_chain = "afftdn=nf=-28:tn=1," if args.denoise else ""
    if args.bgm is not None:
        bgm_path = args.bgm.resolve()
        if not bgm_path.is_file():
            print(json.dumps({"ok": False, "error": f"BGM not found: {bgm_path}"}))
            return 1
        inputs += ["-i", str(bgm_path)]
        filter_parts.append(
            f"[0:a]aformat=sample_rates={args.sample_rate}:channel_layouts=stereo,"
            f"{denoise_chain}highpass=f=80,equalizer=f=3200:t=q:w=1.4:g=1.5,"
            f"acompressor=threshold=-18dB:ratio=2.2:attack=10:release=120:makeup=1.5,"
            f"apad=whole_dur={total_dur:.3f},asplit=2[vo_out][vo_sc]"
        )
        fade_out_st = max(0.0, total_dur - 0.65)
        filter_parts.append(
            f"[1:a]aformat=sample_rates={args.sample_rate}:channel_layouts=stereo,"
            f"aloop=loop=-1:size=2e+09,atrim=0:{total_dur:.3f},highpass=f=45,lowpass=f=4800,"
            f"volume={args.bgm_db}dB,afade=t=in:st=0:d=0.35,afade=t=out:st={fade_out_st:.3f}:d=0.65[bgm_prep]"
        )
        filter_parts.append(
            "[bgm_prep][vo_sc]sidechaincompress=threshold=0.022:ratio=5.5:attack=14:release=220:makeup=1[bgm_ducked]"
        )
        mix_labels.append("[bgm_ducked]")
        next_idx = 2
    else:
        filter_parts.append(
            f"[0:a]aformat=sample_rates={args.sample_rate}:channel_layouts=stereo,"
            f"{denoise_chain}highpass=f=80,equalizer=f=3200:t=q:w=1.4:g=1.5,"
            f"acompressor=threshold=-18dB:ratio=2.2:attack=10:release=120:makeup=1.5,"
            f"apad=whole_dur={total_dur:.3f}[vo_out]"
        )
        next_idx = 1

    for idx, spec in enumerate(args.sfx):
        sfx_path, delay_s, gain_db = parse_sfx_spec(spec)
        inputs += ["-i", str(sfx_path)]
        delay_ms = int(round(delay_s * 1000))
        lbl = f"[sfx_{idx}]"
        delay_part = f",adelay={delay_ms}|{delay_ms}" if delay_ms > 0 else ""
        filter_parts.append(
            f"[{next_idx}:a]aformat=sample_rates={args.sample_rate}:channel_layouts=stereo,"
            f"volume={gain_db}dB{delay_part}{lbl}"
        )
        mix_labels.append(lbl)
        next_idx += 1

    if len(mix_labels) == 1:
        filter_parts.append(f"{mix_labels[0]}atrim=0:{total_dur:.3f}[mixed]")
    else:
        joined = "".join(mix_labels)
        filter_parts.append(
            f"{joined}amix=inputs={len(mix_labels)}:duration=first:dropout_transition=0:normalize=0,"
            f"atrim=0:{total_dur:.3f}[mixed]"
        )

    filter_complex = ";".join(filter_parts)

    with tempfile.TemporaryDirectory(prefix="master_audio_") as td:
        pre_wav = Path(td) / "pre_master.wav"
        subprocess.check_call(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *inputs, "-filter_complex", filter_complex, "-map", "[mixed]", "-c:a", "pcm_s24le", str(pre_wav)]
        )

        # Pass 1: Measure loudness
        p1 = subprocess.run(
            ["ffmpeg", "-hide_banner", "-i", str(pre_wav), "-af", f"loudnorm=I={args.target_lufs}:TP={args.target_tp}:LRA=7:print_format=json", "-f", "null", "-"],
            capture_output=True, text=True, check=True,
        )
        raw_err = p1.stderr
        j0, j1 = raw_err.rfind("{"), raw_err.rfind("}")
        m = json.loads(raw_err[j0 : j1 + 1])

        # Pass 2: Apply linear loudnorm & write target format
        ln = (
            f"loudnorm=I={args.target_lufs}:TP={args.target_tp}:LRA=7:"
            f"measured_I={m['input_i']}:measured_LRA={m['input_lra']}:"
            f"measured_TP={m['input_tp']}:measured_thresh={m['input_thresh']}:"
            f"offset={m['target_offset']}:linear=true:print_format=json"
        )
        ext = out_path.suffix.lower()
        codec_args = ["-c:a", "aac", "-b:a", "192k"] if ext in (".m4a", ".aac") else (
            ["-c:a", "libmp3lame", "-b:a", "192k"] if ext == ".mp3" else ["-c:a", "pcm_s16le"]
        )
        p2 = subprocess.run(
            ["ffmpeg", "-y", "-hide_banner", "-i", str(pre_wav), "-af", ln, "-ar", str(args.sample_rate), *codec_args, str(out_path)],
            capture_output=True, text=True, check=True,
        )
        raw2 = p2.stderr
        k0, k1 = raw2.rfind("{"), raw2.rfind("}")
        m2 = json.loads(raw2[k0 : k1 + 1])

    stems_written: dict[str, str] = {}
    if args.stems_dir is not None:
        sdir = args.stems_dir.resolve()
        sdir.mkdir(parents=True, exist_ok=True)
        vo_stem = sdir / "vo_clean_stem.wav"
        subprocess.check_call(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(vo_path),
                "-af", f"aformat=sample_rates={args.sample_rate}:channel_layouts=stereo,{denoise_chain}highpass=f=80,equalizer=f=3200:t=q:w=1.4:g=1.5,acompressor=threshold=-18dB:ratio=2.2:attack=10:release=120:makeup=1.5,apad=whole_dur={total_dur:.3f},atrim=0:{total_dur:.3f}",
                "-c:a", "pcm_s16le", str(vo_stem),
            ]
        )
        stems_written["vo"] = str(vo_stem)
        if args.bgm is not None:
            bgm_stem = sdir / "bgm_ducked_stem.wav"
            fade_out_st = max(0.0, total_dur - 0.65)
            sc_fc = (
                f"[0:a]aformat=sample_rates={args.sample_rate}:channel_layouts=stereo,apad=whole_dur={total_dur:.3f}[vs];"
                f"[1:a]aformat=sample_rates={args.sample_rate}:channel_layouts=stereo,aloop=loop=-1:size=2e+09,atrim=0:{total_dur:.3f},"
                f"highpass=f=45,lowpass=f=4800,volume={args.bgm_db}dB,afade=t=in:st=0:d=0.35,afade=t=out:st={fade_out_st:.3f}:d=0.65[bp];"
                f"[bp][vs]sidechaincompress=threshold=0.022:ratio=5.5:attack=14:release=220:makeup=1,atrim=0:{total_dur:.3f}[bd]"
            )
            subprocess.check_call(
                ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(vo_path), "-i", str(args.bgm.resolve()), "-filter_complex", sc_fc, "-map", "[bd]", "-c:a", "pcm_s16le", str(bgm_stem)]
            )
            stems_written["bgm"] = str(bgm_stem)

    result = {
        "ok": True,
        "output": str(out_path),
        "duration": round(probe_duration(out_path), 3),
        "sample_rate": args.sample_rate,
        "sfx_count": len(args.sfx),
        "has_bgm": args.bgm is not None,
        "denoise": args.denoise,
        "stems": stems_written,
        "input_lufs": float(m["input_i"]),
        "output_lufs": float(m2["output_i"]),
        "true_peak_dbtp": float(m2["output_tp"]),
        "lra": float(m2["output_lra"]),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
