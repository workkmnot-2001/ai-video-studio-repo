#!/usr/bin/env python3
"""Deep Reference Analyzer for AI Video Studio v2.0.

Analyzes actual frames and audio of a reference video (via FFmpeg + Pillow + numpy + librosa)
to extract a reusable reference_profile.json covering:
  - Visual language (palette, exposure, contrast, saturation, color temp, negative space, grain)
  - Editing & motion language (shot cuts via FFmpeg scdet, shot duration distribution, cut pace,
    inter-frame motion energy, inferred camera movement style)
  - Sound language (volume, silence ratio, BPM & beat regularity via librosa when audio exists)
  - Multi-reference merging by role (typography, motion, color, sound, rhythm)
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def probe_video(path: Path) -> dict[str, Any]:
    raw = subprocess.check_output(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration:stream=codec_type,width,height,r_frame_rate,codec_name",
            "-of", "json", str(path),
        ],
        text=True,
    )
    data = json.loads(raw)
    v = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    a = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)
    return {
        "duration": round(float(data.get("format", {}).get("duration", 0.0) or 0.0), 3),
        "width": int(v.get("width", 0)),
        "height": int(v.get("height", 0)),
        "r_frame_rate": v.get("r_frame_rate", ""),
        "has_audio": a is not None,
    }


def detect_scene_cuts(video_path: Path, threshold: float = 0.28) -> list[float]:
    p = subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-i", str(video_path),
            "-vf", f"select='gt(scene,{threshold})',showinfo",
            "-vsync", "vfr", "-f", "null", "-",
        ],
        capture_output=True, text=True,
    )
    cuts = [round(float(m.group(1)), 3) for m in re.finditer(r"pts_time:([\d.]+)", p.stderr)]
    return cuts


def rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return f"#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"


def analyze_visual_and_motion(video_path: Path, duration: float, sample_fps: float = 1.5) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="ref_frames_") as td:
        out_pat = Path(td) / "f_%04d.jpg"
        max_dur = min(duration, 60.0) if duration > 0 else 15.0
        subprocess.check_call(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-t", f"{max_dur:.2f}", "-i", str(video_path),
                "-vf", f"fps={sample_fps},scale=320:-2",
                "-q:v", "3", str(out_pat),
            ]
        )
        files = sorted(Path(td).glob("f_*.jpg"))
        if not files:
            return {"frames_sampled": 0}

        lumas, contrasts, sats, temps, neg_spaces, grains, motion_diffs = [], [], [], [], [], [], []
        palette_bins: dict[tuple[int, int, int], int] = {}
        prev_gray: np.ndarray | None = None

        for fp in files:
            with Image.open(fp) as im:
                arr = np.asarray(im.convert("RGB"), dtype=np.float32)
            gray = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
            lumas.append(float(gray.mean()))
            contrasts.append(float(gray.std()))

            max_c = arr.max(axis=2)
            min_c = arr.min(axis=2)
            sat = np.where(max_c > 1e-3, (max_c - min_c) / np.maximum(max_c, 1.0), 0.0)
            sats.append(float(sat.mean()))
            # Color temperature proxy: R - B balance
            temps.append(float((arr[:, :, 0] - arr[:, :, 2]).mean()))

            # Negative space proxy: fraction of low-gradient pixels
            gx = np.abs(np.diff(gray, axis=1))
            gy = np.abs(np.diff(gray, axis=0))
            grad = 0.5 * (gx[:-1, :] + gy[:, :-1])
            neg_spaces.append(float(np.mean(grad < 6.0)))
            grains.append(float(np.std(grad)))

            # Quantized palette histogram (32-step buckets)
            q = (arr[::4, ::4, :] // 32 * 32 + 16).clip(0, 255).astype(np.int32).reshape(-1, 3)
            for r, g, b in q:
                key = (int(r), int(g), int(b))
                palette_bins[key] = palette_bins.get(key, 0) + 1

            if prev_gray is not None and prev_gray.shape == gray.shape:
                motion_diffs.append(float(np.mean(np.abs(gray - prev_gray))))
            prev_gray = gray

        top_colors = [rgb_to_hex(k) for k, _ in sorted(palette_bins.items(), key=lambda x: -x[1])[:5]]
        mean_luma = round(float(np.mean(lumas)), 1)
        mean_temp = round(float(np.mean(temps)), 1)
        mean_motion = round(float(np.mean(motion_diffs)), 2) if motion_diffs else 0.0

        lighting_style = "dark_moody" if mean_luma < 85 else ("bright_high_key" if mean_luma > 165 else "balanced_editorial")
        temp_label = "warm" if mean_temp > 12 else ("cool" if mean_temp < -12 else "neutral")
        motion_style = "high_energy_dynamic" if mean_motion > 18 else ("controlled_intentional" if mean_motion > 4.5 else "still_or_subtle_push")

        return {
            "frames_sampled": len(files),
            "dominant_palette_hex": top_colors,
            "mean_exposure_luma_0_255": mean_luma,
            "mean_contrast_std": round(float(np.mean(contrasts)), 1),
            "mean_saturation_0_1": round(float(np.mean(sats)), 3),
            "color_temperature_rb_delta": mean_temp,
            "color_temperature_label": temp_label,
            "lighting_style": lighting_style,
            "negative_space_ratio": round(float(np.mean(neg_spaces)), 3),
            "texture_grain_index": round(float(np.mean(grains)), 2),
            "interframe_motion_energy": mean_motion,
            "inferred_camera_motion": motion_style,
        }


def analyze_audio_reference(video_path: Path, duration: float) -> dict[str, Any]:
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(video_path), "-af", "volumedetect,silencedetect=n=-35dB:d=0.4", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    mean_m = re.search(r"mean_volume:\s*([-\d.]+)\s*dB", p.stderr)
    max_m = re.search(r"max_volume:\s*([-\d.]+)\s*dB", p.stderr)
    sil_durs = [float(m.group(1)) for m in re.finditer(r"silence_duration:\s*([\d.]+)", p.stderr)]
    silence_total = round(sum(sil_durs), 2)

    bpm = None
    beat_count = 0
    try:
        import librosa

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
            tmp_wav = Path(tf.name)
        try:
            subprocess.check_call(
                ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-t", "45", "-i", str(video_path), "-vn", "-ac", "1", "-ar", "22050", str(tmp_wav)]
            )
            y, sr = librosa.load(str(tmp_wav), sr=22050, mono=True)
            if len(y) > sr:
                tempo, beats = librosa.beat.beat_track(y=y, sr=sr)
                bpm = round(float(tempo[0]) if hasattr(tempo, "__len__") else float(tempo), 1)
                beat_count = int(len(beats))
        finally:
            tmp_wav.unlink(missing_ok=True)
    except Exception:
        pass

    return {
        "mean_volume_db": float(mean_m.group(1)) if mean_m else None,
        "max_volume_db": float(max_m.group(1)) if max_m else None,
        "silence_segments": len(sil_durs),
        "silence_ratio": round(silence_total / max(0.1, duration), 3),
        "estimated_bpm": bpm,
        "detected_beats": beat_count,
    }


def analyze_reference(video_path: Path, role: str = "general") -> dict[str, Any]:
    video_path = video_path.resolve()
    if not video_path.is_file():
        raise FileNotFoundError(f"Reference video not found: {video_path}")

    meta = probe_video(video_path)
    dur = meta["duration"]
    cuts = detect_scene_cuts(video_path)
    boundaries = [0.0] + cuts + ([dur] if dur > 0 else [])
    shot_durs = [round(boundaries[i + 1] - boundaries[i], 2) for i in range(len(boundaries) - 1) if boundaries[i + 1] - boundaries[i] > 0.05]
    avg_shot = round(float(np.mean(shot_durs)), 2) if shot_durs else dur
    med_shot = round(float(np.median(shot_durs)), 2) if shot_durs else dur
    cuts_per_min = round(len(cuts) / max(0.05, dur / 60.0), 1) if dur > 0 else 0.0

    visual = analyze_visual_and_motion(video_path, dur)
    audio = analyze_audio_reference(video_path, dur) if meta["has_audio"] else {"has_audio": False}

    pacing_label = "fast_short_form" if avg_shot < 2.2 else ("moderate_editorial" if avg_shot < 4.5 else "deliberate_cinematic")
    palette = visual.get("dominant_palette_hex", [])
    design_rules = {
        "lighting_style": visual.get("lighting_style"),
        "color_temperature": visual.get("color_temperature_label"),
        "palette_override": {"background": palette[0], "accent": palette[-1]} if len(palette) >= 2 else {},
        "target_negative_space_ratio": visual.get("negative_space_ratio"),
    }
    editorial_patterns = {
        "pacing_style": pacing_label,
        "avg_shot_s": avg_shot,
        "median_shot_s": med_shot,
        "cuts_per_min": cuts_per_min,
        "shot_count": len(shot_durs),
    }
    motion_rules = {
        "camera_energy": visual.get("inferred_camera_motion"),
        "interframe_motion_energy": visual.get("interframe_motion_energy"),
        "avoid_constant_shake": True,
    }
    sound_rules = {
        "estimated_bpm": audio.get("estimated_bpm"),
        "silence_ratio": audio.get("silence_ratio"),
        "target_lufs": -14.0,
        "target_tp_dbtp": -1.5,
    }

    return {
        "schema_version": "2.0",
        "analyzed_at": now_iso(),
        "role": role,
        "source": str(video_path),
        "media_info": meta,
        "observed_characteristics": {
            "visual": visual,
            "editing": {"scene_cut_timestamps": cuts, "shot_durations_s": shot_durs, **editorial_patterns},
            "audio": audio,
            "typography": {
                "note": "Exact font family requires visual inspection or metadata; never fabricated from pixels alone.",
                "requires_human_or_vlm_font_check": True,
            },
        },
        "confidence": {
            "visual_metrics": 0.9,
            "editing_rhythm": 0.85 if cuts else 0.65,
            "audio_bpm": 0.75 if audio.get("estimated_bpm") else 0.0,
            "exact_font_identification": 0.0,
        },
        "editorial_patterns": editorial_patterns,
        "design_rules": design_rules,
        "motion_rules": motion_rules,
        "sound_rules": sound_rules,
        "adaptation_recommendations": [
            f"Adapt {pacing_label} rhythm (~{avg_shot}s avg shot) to the new script's semantic beats rather than copying exact cut timestamps.",
            f"Match {visual.get('lighting_style', 'balanced')} tone and {visual.get('color_temperature_label', 'neutral')} color balance.",
            "Preserve original content authenticity — do not replicate protected scenes or third-party assets.",
        ],
        "characteristics_to_avoid": [
            "blind_shot_for_shot_cloning",
            "unmotivated_transition_repetition",
            "unverified_font_name_claims",
        ],
    }


def merge_reference_profiles(role_paths: dict[str, Path]) -> dict[str, Any]:
    """Combine multiple role-specific reference profiles (e.g. color=A, motion=B, sound=C, rhythm=D)."""
    merged: dict[str, Any] = {
        "schema_version": "2.0",
        "analyzed_at": now_iso(),
        "mode": "multi_reference_composite",
        "sources_by_role": {},
        "editorial_patterns": {},
        "design_rules": {},
        "motion_rules": {},
        "sound_rules": {},
        "typography_rules": {},
        "conflict_resolution_policy": "Explicit role assignment overrides general profile; current user brief overrides all.",
    }
    for role, p in role_paths.items():
        prof = json.loads(p.read_text(encoding="utf-8"))
        merged["sources_by_role"][role] = prof.get("source", str(p))
        if role in ("color", "visual", "general"):
            merged["design_rules"].update(prof.get("design_rules", {}))
        if role in ("motion", "general"):
            merged["motion_rules"].update(prof.get("motion_rules", {}))
        if role in ("rhythm", "editing", "general"):
            merged["editorial_patterns"].update(prof.get("editorial_patterns", {}))
        if role in ("sound", "audio", "general"):
            merged["sound_rules"].update(prof.get("sound_rules", {}))
        if role in ("typography", "general"):
            merged["typography_rules"].update(prof.get("observed_characteristics", {}).get("typography", {}))
    return merged


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="AI Video Studio v2.0 Deep Reference Analyzer")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_an = sub.add_parser("analyze", help="Analyze a real reference video -> reference_profile.json")
    p_an.add_argument("video", type=Path)
    p_an.add_argument("--role", choices=("general", "typography", "motion", "color", "sound", "rhythm"), default="general")
    p_an.add_argument("--out", type=Path, required=True)

    p_mg = sub.add_parser("merge", help="Merge multiple role-specific reference profiles")
    p_mg.add_argument("--role-profile", action="append", required=True, help="role=path/to/profile.json")
    p_mg.add_argument("--out", type=Path, required=True)

    args = parser.parse_args()
    if args.cmd == "analyze":
        res = analyze_reference(args.video, role=args.role)
    elif args.cmd == "merge":
        mapping: dict[str, Path] = {}
        for item in args.role_profile:
            if "=" not in item:
                raise ValueError(f"Expected role=path, got: {item}")
            r, p_str = item.split("=", 1)
            mapping[r.strip().lower()] = Path(p_str.strip()).resolve()
        res = merge_reference_profiles(mapping)
    else:
        return 1

    args.out.resolve().parent.mkdir(parents=True, exist_ok=True)
    args.out.resolve().write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"ok": True, "out": str(args.out.resolve()), "summary": {
        "role": res.get("role", res.get("mode")),
        "editorial_patterns": res.get("editorial_patterns"),
        "design_rules": res.get("design_rules"),
        "motion_rules": res.get("motion_rules"),
        "sound_rules": res.get("sound_rules"),
    }}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
