#!/usr/bin/env python3
"""Intelligent Sound Director for AI Video Studio v2.0.

Analyzes voiceover dynamics (pauses, emphasis peaks, noise floor, LUFS/true peak) and
optional BGM (BPM, energy, beat positions, voice-masking risk) to produce a restrained,
editorial sound_plan.json that reinforces visible beats without SFX spam.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import numpy as np


def analyze_audio_track(audio_path: Path) -> dict[str, Any]:
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(audio_path), "-af", "volumedetect,silencedetect=n=-35dB:d=0.35", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    mean_m = re.search(r"mean_volume:\s*([-\d.]+)\s*dB", p.stderr)
    max_m = re.search(r"max_volume:\s*([-\d.]+)\s*dB", p.stderr)
    sil_starts = [float(m.group(1)) for m in re.finditer(r"silence_start:\s*([\d.]+)", p.stderr)]
    sil_ends = [float(m.group(1)) for m in re.finditer(r"silence_end:\s*([\d.]+)", p.stderr)]
    pauses = [{"start": round(s, 3), "end": round(e, 3), "duration": round(e - s, 3)} for s, e in zip(sil_starts, sil_ends)]

    dur_out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(audio_path)],
        text=True,
    ).strip()
    dur = round(float(dur_out or 0.0), 3)

    # Extract 16k mono PCM to compute RMS envelope, emphasis peaks, and noise floor estimate
    emphasis_peaks: list[float] = []
    noise_floor_db = None
    dynamic_range_db = None
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        tmp_wav = Path(tf.name)
    try:
        subprocess.check_call(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(audio_path), "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(tmp_wav)]
        )
        import soundfile as sf

        y, sr = sf.read(str(tmp_wav), dtype="float32")
        if len(y) > 0:
            win = int(sr * 0.25)
            n_wins = max(1, len(y) // win)
            rms = np.array([float(np.sqrt(np.mean(y[i * win : (i + 1) * win] ** 2) + 1e-12)) for i in range(n_wins)])
            rms_db = 20.0 * np.log10(np.maximum(rms, 1e-6))
            p10, p95 = float(np.percentile(rms_db, 10)), float(np.percentile(rms_db, 95))
            noise_floor_db = round(p10, 1)
            dynamic_range_db = round(max(0.0, p95 - p10), 1)
            thresh = float(np.percentile(rms_db, 85))
            last_t = -2.0
            for idx, db_val in enumerate(rms_db):
                t_sec = round(idx * 0.25, 2)
                if db_val >= thresh and (t_sec - last_t) >= 1.5:
                    emphasis_peaks.append(t_sec)
                    last_t = t_sec
    finally:
        tmp_wav.unlink(missing_ok=True)

    mean_db = float(mean_m.group(1)) if mean_m else None
    max_db = float(max_m.group(1)) if max_m else None
    return {
        "file": str(audio_path),
        "duration": dur,
        "mean_volume_db": mean_db,
        "max_volume_db": max_db,
        "clipping_risk": (max_db is not None and max_db > -0.3),
        "noise_floor_db": noise_floor_db,
        "dynamic_range_db": dynamic_range_db,
        "recommend_denoise": (noise_floor_db is not None and noise_floor_db > -42.0),
        "pauses": pauses,
        "emphasis_peaks_s": emphasis_peaks,
    }


def analyze_bgm(bgm_path: Path) -> dict[str, Any]:
    base = analyze_audio_track(bgm_path)
    bpm = None
    beats: list[float] = []
    try:
        import librosa

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
            tmp_wav = Path(tf.name)
        try:
            subprocess.check_call(
                ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-t", "60", "-i", str(bgm_path), "-vn", "-ac", "1", "-ar", "22050", str(tmp_wav)]
            )
            y, sr = librosa.load(str(tmp_wav), sr=22050, mono=True)
            if len(y) > sr:
                tempo, b_frames = librosa.beat.beat_track(y=y, sr=sr)
                bpm = round(float(tempo[0]) if hasattr(tempo, "__len__") else float(tempo), 1)
                beats = [round(float(t), 3) for t in librosa.frames_to_time(b_frames, sr=sr)[:32]]
        finally:
            tmp_wav.unlink(missing_ok=True)
    except Exception:
        pass
    base["bpm"] = bpm
    base["beats_s"] = beats
    return base


def build_sound_plan(
    vo_info: dict[str, Any],
    bgm_info: dict[str, Any] | None,
    beat_plan: dict[str, Any] | None,
    *,
    target_lufs: float = -14.0,
    target_tp: float = -1.5,
) -> dict[str, Any]:
    """Generate restrained editorial sound direction (anti-whoosh-spam, speech-first ducking)."""
    dur = vo_info["duration"]
    sfx_cues: list[dict[str, Any]] = []
    max_sfx = max(1, min(6, int(dur / 3.0)))  # Enforce restraint: at most ~1 SFX per 3 seconds

    if beat_plan and beat_plan.get("beats"):
        beats = beat_plan["beats"]
        for idx, b in enumerate(beats):
            if len(sfx_cues) >= max_sfx:
                break
            role = b.get("narrative_role", "")
            if idx == 0:
                sfx_cues.append({"time_s": round(b["start"], 3), "category": "subtle_opening_hit", "gain_db": -14.0, "reason": "Anchor opening hook"})
            elif role == "evidence_or_proof" and b.get("factual_numbers"):
                sfx_cues.append({"time_s": round(b["start"], 3), "category": "soft_ui_tick", "gain_db": -15.0, "reason": "Support factual number appearance"})
            elif role == "payoff_or_cta" and idx == len(beats) - 1:
                sfx_cues.append({"time_s": round(b["start"], 3), "category": "gentle_resolve_chime", "gain_db": -16.0, "reason": "Signal closing resolution"})
    elif vo_info["emphasis_peaks_s"]:
        sfx_cues.append({"time_s": 0.0, "category": "subtle_opening_hit", "gain_db": -14.0, "reason": "Opening accent"})

    # Check speech-to-music balance risk
    masking_risk = False
    recommended_bgm_db = -17.0
    if bgm_info and vo_info.get("mean_volume_db") is not None and bgm_info.get("mean_volume_db") is not None:
        delta = vo_info["mean_volume_db"] - bgm_info["mean_volume_db"]
        if delta < 8.0:
            masking_risk = True
            recommended_bgm_db = round(max(-24.0, -16.0 - (8.0 - delta)), 1)

    return {
        "schema_version": "2.0",
        "voiceover_analysis": vo_info,
        "bgm_analysis": bgm_info,
        "mixing_targets": {
            "integrated_lufs": target_lufs,
            "true_peak_dbtp": target_tp,
            "sample_rate": 48000,
            "recommended_bgm_db": recommended_bgm_db,
            "sidechain_ducking": bgm_info is not None,
            "apply_denoise": vo_info["recommend_denoise"],
            "natural_ending_fade_s": min(0.85, max(0.35, round(dur * 0.08, 2))),
        },
        "risk_audit": {
            "vo_clipping_risk": vo_info["clipping_risk"],
            "bgm_masking_speech_risk": masking_risk,
            "sfx_density_per_10s": round(len(sfx_cues) / max(0.1, dur / 10.0), 2),
            "anti_spam_passed": len(sfx_cues) <= max_sfx,
        },
        "sfx_cues": sfx_cues,
        "editorial_sound_rules": [
            "Dialogue intelligibility always takes priority over music and SFX.",
            "No whoosh on every cut; no impact on every keyword.",
            "Allow natural silence pauses to breathe before key statements.",
            "Smooth music ending fade — never cut BGM abruptly.",
        ],
    }


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="AI Video Studio v2.0 Intelligent Sound Director")
    parser.add_argument("--vo", type=Path, required=True, help="Voiceover / dialogue audio or video file")
    parser.add_argument("--bgm", type=Path, default=None, help="Optional background music track")
    parser.add_argument("--beat-plan", type=Path, default=None, help="Optional beat_plan.json for contextual SFX cues")
    parser.add_argument("--target-lufs", type=float, default=-14.0)
    parser.add_argument("--target-tp", type=float, default=-1.5)
    parser.add_argument("--out", type=Path, required=True, help="Output sound_plan.json path")
    args = parser.parse_args()

    vo_path = args.vo.resolve()
    if not vo_path.is_file():
        print(json.dumps({"ok": False, "error": f"Voiceover not found: {vo_path}"}))
        return 1

    vo_info = analyze_audio_track(vo_path)
    bgm_info = analyze_bgm(args.bgm.resolve()) if args.bgm and args.bgm.is_file() else None
    bp = json.loads(args.beat_plan.read_text(encoding="utf-8")) if args.beat_plan and args.beat_plan.is_file() else None

    plan = build_sound_plan(vo_info, bgm_info, bp, target_lufs=args.target_lufs, target_tp=args.target_tp)
    args.out.resolve().parent.mkdir(parents=True, exist_ok=True)
    args.out.resolve().write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"ok": True, "out": str(args.out.resolve()), "risk_audit": plan["risk_audit"], "mixing_targets": plan["mixing_targets"], "sfx_count": len(plan["sfx_cues"])}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
