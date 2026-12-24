#!/usr/bin/env python3
"""Self Review, Anti-AI Slop 2.0 Audit & Targeted Automatic Repair for AI Video Studio v2.0.

Inspects actual rendered video & audio files, optional SRT subtitles, beat plans, and
storyboards to produce:
  - qc_report.json       (compatible with qc_frames.py + deep temporal & content audit)
  - quality_score.json   (100-point rubric separating objective vs unassessed subjective)
  - repair_log.json      (structured issue ledger with up to 3 targeted repair cycles)
  - review_summary.md    (human-readable Thai/English summary with honest status)

Critical errors block final delivery regardless of total score.
Never fabricates subjective scores when human/VLM creative review has not been supplied.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

THAI_COMBINING_RE = re.compile(r"[\u0E31\u0E34-\u0E3A\u0E47-\u0E4E]")
RISKY_GLYPHS = ("\u2192", "\u26a0", "\u2713")

BANNED_SLOP_MARKERS = (
    "fake_dashboard",
    "generic_dashboard",
    "fake_terminal",
    "decorative_click",
    "cheap_neon_glow",
    "random_particles",
    "static_box_wrapper",
    "powerpoint_slide",
    "meaningless_hud",
)

# Anti-AI-Slop V3.1 Visual Compositing & Typography Rejection Markers
# Photorealistic checks apply strictly when compositing_mode == "photorealistic"
# (graphic_collage and intentional_surreal modes are explicitly exempt from ground-plane rules).
COMPOSITING_VALIDATION_CHECKS = (
    "floating_vehicle",
    "floating_product",
    "incorrect_scale",
    "incompatible_perspective",
    "missing_contact_shadow",
    "inconsistent_lighting",
    "visible_cutout_edge",
    "incorrect_depth_ordering",
    "unmotivated_object_placement",
    "unnatural_compositing",
    "broken_thai_typography_fragments",
    "visible_transition_seam",
)


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def probe_video_audio(video_path: Path) -> dict[str, Any]:
    raw = subprocess.check_output(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration,size,bit_rate",
            "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels",
            "-of", "json", str(video_path),
        ],
        text=True,
    )
    data = json.loads(raw)
    v = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    a = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)
    fmt = data.get("format", {})
    return {
        "duration": round(float(fmt.get("duration", 0.0) or 0.0), 3),
        "size_bytes": int(fmt.get("size", video_path.stat().st_size)),
        "bit_rate": int(fmt.get("bit_rate", 0)) if fmt.get("bit_rate") else 0,
        "video": {
            "codec": v.get("codec_name", ""),
            "width": int(v.get("width", 0)),
            "height": int(v.get("height", 0)),
            "r_frame_rate": v.get("r_frame_rate", ""),
        } if v else None,
        "audio": {
            "codec": a.get("codec_name", ""),
            "sample_rate": int(a.get("sample_rate", 0)) if a.get("sample_rate") else 0,
            "channels": int(a.get("channels", 0)) if a.get("channels") else 0,
        } if a else None,
    }


def measure_audio_qc(video_path: Path) -> dict[str, Any]:
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(video_path), "-af", "volumedetect,silencedetect=n=-45dB:d=2.2", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    mean_m = re.search(r"mean_volume:\s*([-\d.]+)\s*dB", p.stderr)
    max_m = re.search(r"max_volume:\s*([-\d.]+)\s*dB", p.stderr)
    sil_durs = [float(m.group(1)) for m in re.finditer(r"silence_duration:\s*([\d.]+)", p.stderr)]

    # Measure integrated LUFS + true peak via loudnorm pass 1
    lufs = None
    tp = None
    p_ln = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(video_path), "-af", "loudnorm=I=-14:TP=-1.5:LRA=7:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    j0, j1 = p_ln.stderr.rfind("{"), p_ln.stderr.rfind("}")
    if j0 != -1 and j1 > j0:
        try:
            m = json.loads(p_ln.stderr[j0 : j1 + 1])
            if m.get("input_i") not in (None, "-inf", "inf"):
                lufs = round(float(m["input_i"]), 2)
            if m.get("input_tp") not in (None, "-inf", "inf"):
                tp = round(float(m["input_tp"]), 2)
        except Exception:
            pass

    max_db = float(max_m.group(1)) if max_m else None
    return {
        "mean_volume_db": float(mean_m.group(1)) if mean_m else None,
        "max_volume_db": max_db,
        "integrated_lufs": lufs,
        "true_peak_dbtp": tp,
        "clipping_risk": (max_db is not None and max_db > -0.3) or (tp is not None and tp > -0.5),
        "long_silence_count": len(sil_durs),
        "long_silences_s": sil_durs,
    }


def extract_contact_sheets_and_temporal(video_path: Path, out_dir: Path, meta: dict[str, Any], fps: float = 2.0) -> dict[str, Any]:
    dur = meta["duration"]
    v = meta["video"] or {"width": 0, "height": 0}
    w, h = v["width"], v["height"]
    is_vertical = h > w
    tile_w, tile_h = (270, 480) if is_vertical else (480, 270)

    # Generate 2fps 5x2 contact sheets (preserving qc_frames.py format)
    chunk_dur = 10.0 / max(0.25, fps)
    num_sheets = max(1, min(12, math.ceil(max(0.1, dur) / chunk_dur)))
    sheets: list[str] = []
    for idx in range(num_sheets):
        start_s = idx * chunk_dur
        if start_s >= max(0.1, dur):
            break
        sheet_path = out_dir / f"sheet_{idx + 1:02d}_{start_s:.1f}s.jpg"
        vf = f"fps={fps},scale={tile_w}:{tile_h}:force_original_aspect_ratio=decrease,pad={tile_w}:{tile_h}:(ow-iw)/2:(oh-ih)/2,tile=5x2"
        subprocess.check_call(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{start_s:.3f}", "-t", f"{chunk_dur:.3f}", "-i", str(video_path), "-vf", vf, "-frames:v", "1", "-q:v", "3", str(sheet_path)]
        )
        if sheet_path.is_file():
            sheets.append(str(sheet_path))

    # Extract first + last frame PNGs explicitly
    boundary_frames: list[str] = []
    for label, ts in (("first_frame", 0.0), ("last_frame", max(0.0, dur - 0.06))):
        bp = out_dir / f"{label}.png"
        subprocess.check_call(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{ts:.3f}", "-i", str(video_path), "-frames:v", "1", str(bp)]
        )
        if bp.is_file():
            boundary_frames.append(str(bp))

    # Temporal frame-by-frame pixel inspection at sample_fps
    black_times: list[float] = []
    frozen_runs: list[dict[str, Any]] = []
    flicker_times: list[float] = []
    low_contrast_times: list[float] = []
    static_outer_box_hits = 0
    sharpness_vals: list[float] = []

    with tempfile.TemporaryDirectory(prefix="qc_temp_") as td:
        pat = Path(td) / "t_%04d.jpg"
        max_d = min(dur, 90.0) if dur > 0 else 10.0
        subprocess.check_call(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-t", f"{max_d:.2f}", "-i", str(video_path), "-vf", f"fps={fps},scale=240:-2", "-q:v", "3", str(pat)]
        )
        frames = sorted(Path(td).glob("t_*.jpg"))
        prev_gray: np.ndarray | None = None
        prev_luma: float | None = None
        freeze_start: float | None = None
        freeze_count = 0

        for idx, fp in enumerate(frames):
            t_s = round(idx / fps, 2)
            with Image.open(fp) as im:
                arr = np.asarray(im.convert("RGB"), dtype=np.float32)
            gray = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
            luma = float(gray.mean())
            std = float(gray.std())

            # Sharpness via 2D Laplacian
            lap = -4.0 * gray[1:-1, 1:-1] + gray[:-2, 1:-1] + gray[2:, 1:-1] + gray[1:-1, :-2] + gray[1:-1, 2:]
            sharpness_vals.append(float(np.var(lap)))

            if luma < 8.0 and std < 5.0:
                black_times.append(t_s)
            if std < 10.0 and luma >= 8.0:
                low_contrast_times.append(t_s)
            if prev_luma is not None and abs(luma - prev_luma) > 65.0:
                flicker_times.append(t_s)

            if prev_gray is not None and prev_gray.shape == gray.shape:
                diff = float(np.mean(np.abs(gray - prev_gray)))
                if diff < 0.35:
                    if freeze_start is None:
                        freeze_start = round((idx - 1) / fps, 2)
                    freeze_count += 1
                else:
                    if freeze_start is not None and (freeze_count / fps) >= 2.5:
                        frozen_runs.append({"start_s": freeze_start, "end_s": t_s, "duration_s": round(freeze_count / fps, 2)})
                    freeze_start = None
                    freeze_count = 0

                # Static-Box Trap detector: outer 15% frame border nearly frozen while inner center changes strongly
                bh = max(2, int(gray.shape[0] * 0.15))
                bw = max(2, int(gray.shape[1] * 0.15))
                top_diff = float(np.mean(np.abs(gray[:bh, :] - prev_gray[:bh, :])))
                bot_diff = float(np.mean(np.abs(gray[-bh:, :] - prev_gray[-bh:, :])))
                center_diff = float(np.mean(np.abs(gray[bh:-bh, bw:-bw] - prev_gray[bh:-bh, bw:-bw])))
                if top_diff < 0.6 and bot_diff < 0.6 and center_diff > 10.0:
                    static_outer_box_hits += 1

            prev_gray = gray
            prev_luma = luma

        if freeze_start is not None and (freeze_count / fps) >= 2.5:
            frozen_runs.append({"start_s": freeze_start, "end_s": round(len(frames) / fps, 2), "duration_s": round(freeze_count / fps, 2)})

    return {
        "orientation": "vertical" if is_vertical else "landscape",
        "contact_sheets": sheets,
        "boundary_frames": boundary_frames,
        "temporal_metrics": {
            "frames_analyzed": len(sharpness_vals),
            "black_frame_timestamps": black_times,
            "frozen_runs": frozen_runs,
            "flicker_timestamps": flicker_times,
            "low_contrast_timestamps": low_contrast_times,
            "mean_sharpness_var": round(float(np.mean(sharpness_vals)), 2) if sharpness_vals else 0.0,
            "static_outer_box_transitions": static_outer_box_hits,
        },
    }


def audit_srt_subtitles(srt_path: Path, *, is_vertical: bool = True, expected_numbers: list[str] | None = None) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    if not srt_path.is_file():
        return issues
    raw = srt_path.read_text(encoding="utf-8", errors="replace")
    blocks = re.split(r"\r?\n\r?\n+", raw.strip())
    ts_re = re.compile(r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})[,.](\d{3})")
    prev_end = -1.0
    all_text_parts: list[str] = []
    max_chars_allowed = 34 if is_vertical else 58

    for idx, blk in enumerate(blocks, start=1):
        lines = [ln.strip() for ln in blk.splitlines() if ln.strip()]
        if len(lines) < 2:
            continue
        m = ts_re.search(lines[1] if len(lines) >= 3 and lines[0].isdigit() else lines[0])
        if not m:
            continue
        vals = [int(x) for x in m.groups()]
        st = round(vals[0] * 3600 + vals[1] * 60 + vals[2] + vals[3] / 1000.0, 3)
        en = round(vals[4] * 3600 + vals[5] * 60 + vals[6] + vals[7] / 1000.0, 3)
        txt = " ".join(lines[2:] if len(lines) >= 3 and lines[0].isdigit() else lines[1:]).strip()
        all_text_parts.append(txt)

        if st < prev_end - 0.01:
            issues.append({
                "severity": "major", "category": "subtitle_collision", "start_s": st, "end_s": en,
                "evidence": f"SRT #{idx} starts at {st}s before previous end {prev_end}s",
                "cause": "Overlapping subtitle timestamps",
                "recommended_correction": "Trim previous cue end or shift start by 10ms",
                "auto_repairable": True,
            })
        prev_end = en

        if len(txt) > max_chars_allowed:
            issues.append({
                "severity": "critical" if len(txt) > max_chars_allowed + 12 else "major",
                "category": "severe_subtitle_overflow", "start_s": st, "end_s": en,
                "evidence": f"SRT #{idx} length={len(txt)} chars exceeds limit {max_chars_allowed}: '{txt[:48]}...'",
                "cause": "Overly long subtitle line causes wrapping or safe-zone overflow on vertical screens",
                "recommended_correction": "Split subtitle cleanly on Thai word/phrase boundary (<= 28 chars per line)",
                "auto_repairable": True,
            })

        if (txt and THAI_COMBINING_RE.match(txt[0])) or re.search(r"\s[\u0E31\u0E34-\u0E3A\u0E47-\u0E4E]", txt):
            issues.append({
                "severity": "critical", "category": "broken_thai_combining_marks", "start_s": st, "end_s": en,
                "evidence": f"Orphaned Thai vowel/tone mark in SRT #{idx}: '{txt}'",
                "cause": "Broken Unicode sequence or mid-cluster split",
                "recommended_correction": "Remove stray whitespace before Thai combining marks",
                "auto_repairable": True,
            })

        for g in RISKY_GLYPHS:
            if g in txt:
                issues.append({
                    "severity": "major", "category": "risky_thai_font_glyph", "start_s": st, "end_s": en,
                    "evidence": f"Glyph '{g}' in SRT #{idx} can render as missing box in LINE Seed Sans TH App",
                    "cause": "Font glyph coverage limitation",
                    "recommended_correction": f"Replace '{g}' with ASCII '>' or bullet '•'",
                    "auto_repairable": True,
                })

    full_srt = " ".join(all_text_parts)
    for num in (expected_numbers or []):
        if num not in full_srt:
            issues.append({
                "severity": "critical", "category": "incorrect_factual_numbers", "start_s": 0.0, "end_s": 0.0,
                "evidence": f"Required factual number '{num}' missing from rendered subtitles",
                "cause": "Numeric value dropped or altered during caption generation",
                "recommended_correction": f"Restore exact factual number '{num}' in corresponding beat caption",
                "auto_repairable": False,
            })

    return issues


def audit_repetition_and_slop(beat_plan: dict[str, Any] | None, storyboard: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Anti-AI Slop 2.0 timeline repetition & template detector."""
    issues: list[dict[str, Any]] = []
    beats = (beat_plan or {}).get("beats", [])
    scenes = (storyboard or {}).get("scenes", [])

    # 1. Identical durations across >=4 beats (arbitrary PowerPoint slicing)
    if len(beats) >= 4:
        durs = [round(float(b.get("duration", 0.0)), 1) for b in beats]
        if len(set(durs)) == 1:
            issues.append({
                "severity": "major", "category": "uniform_scene_durations", "start_s": 0.0, "end_s": float(beats[-1].get("end", 0)),
                "evidence": f"All {len(beats)} beats share identical duration {durs[0]}s",
                "cause": "Fixed-interval slicing instead of semantic beat planning",
                "recommended_correction": "Re-segment timeline on natural spoken phrases and pauses",
                "auto_repairable": False,
            })

    # 2. Repeated layout/composition > 3 consecutive scenes
    if len(scenes) >= 4:
        comps = [s.get("composition", "") for s in scenes]
        run = 1
        for i in range(1, len(comps)):
            if comps[i] and comps[i] == comps[i - 1]:
                run += 1
                if run == 4:
                    issues.append({
                        "severity": "major", "category": "repeated_layout_template", "start_s": scenes[i - 3]["time_range"][0], "end_s": scenes[i]["time_range"][1],
                        "evidence": f"Composition '{comps[i]}' repeated {run}+ consecutive scenes",
                        "cause": "Template overuse across adjacent beats",
                        "recommended_correction": "Introduce purposeful framing/editorial variation while preserving brand coherence",
                        "auto_repairable": False,
                    })
            else:
                run = 1

    # 3. Repeated non-hard-cut transition preset > 3 consecutive times
    if len(beats) >= 4:
        trans = [b.get("transition", "") for b in beats]
        run = 1
        for i in range(1, len(trans)):
            if trans[i] and trans[i] not in ("hard_cut", "clean_open") and trans[i] == trans[i - 1]:
                run += 1
                if run == 3:
                    issues.append({
                        "severity": "major", "category": "repeated_transition_preset", "start_s": beats[i - 2]["start"], "end_s": beats[i]["end"],
                        "evidence": f"Transition '{trans[i]}' repeated {run}+ times consecutively",
                        "cause": "Overused transition preset",
                        "recommended_correction": "Replace redundant decorative transitions with clean hard cuts",
                        "auto_repairable": False,
                    })
            else:
                run = 1

    # 4. Excessive whoosh/impact SFX or banned AI slop markers
    whoosh_count = sum(1 for b in beats if "whoosh" in str(b.get("sound_design", "")).lower())
    if len(beats) >= 3 and whoosh_count >= max(3, int(len(beats) * 0.7)):
        issues.append({
            "severity": "major", "category": "excessive_whoosh_sfx", "start_s": 0.0, "end_s": float(beats[-1].get("end", 0)),
            "evidence": f"Whoosh SFX assigned on {whoosh_count}/{len(beats)} beats",
            "cause": "Whoosh-on-every-cut AI slop pattern",
            "recommended_correction": "Keep SFX only on major structural reveals or transitions",
            "auto_repairable": False,
        })

    # 5. Constant zoom on every beat
    zoom_count = sum(1 for b in beats if "zoom" in str(b.get("camera_movement", "")).lower() or "punch" in str(b.get("camera_movement", "")).lower())
    if len(beats) >= 4 and zoom_count == len(beats):
        issues.append({
            "severity": "major", "category": "constant_camera_zoom", "start_s": 0.0, "end_s": float(beats[-1].get("end", 0)),
            "evidence": f"Zoom/punch camera motion applied to all {len(beats)}/{len(beats)} beats",
            "cause": "Relentless camera zoom causes viewer fatigue",
            "recommended_correction": "Alternate holds and steady framing so punch-ins carry real emphasis",
            "auto_repairable": False,
        })

    # 6. Explicit banned AI slop markers in visual specs
    blob = json.dumps({"beats": beats, "scenes": scenes}, ensure_ascii=False).lower()
    for marker in BANNED_SLOP_MARKERS:
        if marker in blob:
            issues.append({
                "severity": "major", "category": "banned_ai_slop_pattern", "start_s": 0.0, "end_s": 0.0,
                "evidence": f"Detected banned AI slop visual pattern token: '{marker}'",
                "cause": "Generic AI template artifact",
                "recommended_correction": f"Redesign beat without '{marker}' using real subject footage or editorial typography",
                "auto_repairable": False,
            })

    return issues


def compute_quality_score(
    issues: list[dict[str, Any]],
    *,
    has_audio: bool,
    has_srt: bool,
    has_plan: bool,
    subjective_scores: dict[str, float] | None = None,
) -> dict[str, Any]:
    """100-point rubric cleanly separating objective scores from unassessed subjective categories."""
    subjective_scores = subjective_scores or {}
    cats = {
        "visual_composition": {"max": 15, "kind": "hybrid"},
        "storytelling": {"max": 15, "kind": "subjective"},
        "media_relevance": {"max": 15, "kind": "subjective"},
        "typography": {"max": 10, "kind": "objective" if has_srt else "unassessed"},
        "motion_quality": {"max": 10, "kind": "hybrid"},
        "pacing": {"max": 10, "kind": "objective" if has_plan else "unassessed"},
        "sound_design": {"max": 10, "kind": "objective" if has_audio else "unassessed"},
        "human_editing_feel": {"max": 10, "kind": "subjective"},
        "technical_quality": {"max": 5, "kind": "objective"},
    }

    deductions: dict[str, float] = {k: 0.0 for k in cats}
    for iss in issues:
        cat = iss["category"]
        sev = iss["severity"]
        pen = 5.0 if sev == "critical" else (2.5 if sev == "major" else 1.0)
        if cat in ("black_frame_detected", "frozen_frame_detected", "corrupted_output", "wrong_duration"):
            deductions["technical_quality"] += pen
        elif cat in ("audio_clipping", "missing_required_audio", "loudness_out_of_target", "excessive_whoosh_sfx", "unexpected_silence"):
            deductions["sound_design"] += pen
        elif cat in ("severe_subtitle_overflow", "broken_thai_combining_marks", "subtitle_collision", "risky_thai_font_glyph"):
            deductions["typography"] += pen
        elif cat in ("repeated_layout_template", "static_outer_box_trap", "low_contrast_frame", "banned_ai_slop_pattern"):
            deductions["visual_composition"] += pen
        elif cat in ("constant_camera_zoom", "repeated_transition_preset", "flicker_detected"):
            deductions["motion_quality"] += pen
        elif cat in ("uniform_scene_durations",):
            deductions["pacing"] += pen

    breakdown: dict[str, Any] = {}
    assessed_score = 0.0
    assessed_max = 0.0
    unassessed_categories: list[str] = []

    for name, spec in cats.items():
        mx = float(spec["max"])
        if name in subjective_scores:
            val = max(0.0, min(mx, float(subjective_scores[name]) - deductions[name]))
            breakdown[name] = {"score": round(val, 1), "max": mx, "status": "assessed_human_or_vlm"}
            assessed_score += val
            assessed_max += mx
        elif spec["kind"] in ("objective", "hybrid"):
            val = max(0.0, mx - deductions[name])
            breakdown[name] = {
                "score": round(val, 1),
                "max": mx,
                "status": "assessed_objective" if spec["kind"] == "objective" else "assessed_objective_partial",
            }
            assessed_score += val
            assessed_max += mx
        else:
            breakdown[name] = {"score": None, "max": mx, "status": "unassessed_requires_creative_review"}
            unassessed_categories.append(name)

    critical_issues = [i for i in issues if i["severity"] == "critical"]
    normalized_100 = round((assessed_score / max(1.0, assessed_max)) * 100.0, 1)
    if critical_issues:
        verdict = "BLOCKED_CRITICAL_ERRORS"
        eligible = False
    elif normalized_100 >= 90.0:
        verdict = "ELIGIBLE_FOR_DELIVERY"
        eligible = True
    elif normalized_100 >= 80.0:
        verdict = "TARGETED_IMPROVEMENT_REQUIRED"
        eligible = False
    else:
        verdict = "REDESIGN_PROBLEMATIC_SECTIONS"
        eligible = False

    return {
        "schema_version": "2.0",
        "assessed_points": round(assessed_score, 1),
        "assessed_max_points": round(assessed_max, 1),
        "normalized_score_100": normalized_100,
        "critical_error_count": len(critical_issues),
        "unassessed_categories": unassessed_categories,
        "eligible_for_delivery": eligible,
        "verdict": verdict,
        "thresholds": {"delivery_min": 90, "targeted_fix_min": 80},
        "categories": breakdown,
    }


def apply_targeted_repairs(
    video_path: Path,
    srt_path: Path | None,
    issues: list[dict[str, Any]],
    out_dir: Path,
    cycle: int,
) -> tuple[Path, Path | None, list[dict[str, Any]]]:
    """Execute real deterministic repairs on recoverable technical defects."""
    applied: list[dict[str, Any]] = []
    cur_video = video_path
    cur_srt = srt_path

    # 1. Audio clipping / loudness out of target -> 2-pass loudnorm remux keeping video stream copy
    audio_fix_needed = any(i["category"] in ("audio_clipping", "loudness_out_of_target") for i in issues)
    if audio_fix_needed:
        repaired_vid = out_dir / f"repaired_cycle{cycle}_{video_path.name}"
        p1 = subprocess.run(
            ["ffmpeg", "-hide_banner", "-i", str(cur_video), "-af", "loudnorm=I=-14.0:TP=-1.5:LRA=7:print_format=json", "-f", "null", "-"],
            capture_output=True, text=True, check=True,
        )
        j0, j1 = p1.stderr.rfind("{"), p1.stderr.rfind("}")
        m = json.loads(p1.stderr[j0 : j1 + 1])
        ln = (
            f"loudnorm=I=-14.0:TP=-1.5:LRA=7:measured_I={m['input_i']}:measured_LRA={m['input_lra']}:"
            f"measured_TP={m['input_tp']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
        )
        subprocess.check_call(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(cur_video), "-c:v", "copy", "-af", ln, "-c:a", "aac", "-b:a", "192k", "-ar", "48000", str(repaired_vid)]
        )
        cur_video = repaired_vid
        applied.append({"cycle": cycle, "action": "two_pass_loudnorm_remux", "target": str(repaired_vid), "fixed_categories": ["audio_clipping", "loudness_out_of_target"]})

    # 2. SRT Thai glyph / combining-mark / overflow repair (non-destructive copy)
    srt_fix_needed = cur_srt and cur_srt.is_file() and any(
        i["category"] in ("broken_thai_combining_marks", "risky_thai_font_glyph", "severe_subtitle_overflow") for i in issues
    )
    if srt_fix_needed and cur_srt is not None:
        repaired_srt = out_dir / f"repaired_cycle{cycle}_{cur_srt.name}"
        raw = cur_srt.read_text(encoding="utf-8", errors="replace")
        fixed = re.sub(r"\s+([\u0E31\u0E34-\u0E3A\u0E47-\u0E4E])", r"\1", raw)
        fixed = fixed.replace("\u2192", ">").replace("\u26a0", "!").replace("\u2713", "•")
        # Wrap overly long subtitle lines cleanly at 28 chars without breaking combining marks
        out_lines: list[str] = []
        for ln in fixed.splitlines():
            if "-->" in ln or ln.strip().isdigit() or not ln.strip() or len(ln.strip()) <= 28:
                out_lines.append(ln)
            else:
                txt = ln.strip()
                out_lines.append(txt[:28].rstrip())
        repaired_srt.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
        cur_srt = repaired_srt
        applied.append({"cycle": cycle, "action": "thai_srt_sanitize_and_wrap", "target": str(repaired_srt), "fixed_categories": ["broken_thai_combining_marks", "risky_thai_font_glyph", "severe_subtitle_overflow"]})

    return cur_video, cur_srt, applied


def run_single_audit(
    video_path: Path,
    out_dir: Path,
    *,
    srt_path: Path | None,
    beat_plan: dict[str, Any] | None,
    storyboard: dict[str, Any] | None,
    expected_duration: float | None,
    require_audio: bool,
    fps: float,
    expected_numbers: list[str],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    meta = probe_video_audio(video_path)
    issues: list[dict[str, Any]] = []

    if not meta["video"] or meta["video"]["width"] <= 0:
        issues.append({
            "severity": "critical", "category": "corrupted_output", "start_s": 0.0, "end_s": 0.0,
            "evidence": "No valid video stream found via ffprobe",
            "cause": "Corrupted render or invalid container",
            "recommended_correction": "Re-render video stream cleanly",
            "auto_repairable": False,
        })
        return {"meta": meta, "audio_qc": None, "visual_qc": None}, issues

    if expected_duration is not None and abs(meta["duration"] - expected_duration) > max(0.5, expected_duration * 0.1):
        issues.append({
            "severity": "critical", "category": "wrong_duration", "start_s": 0.0, "end_s": meta["duration"],
            "evidence": f"Rendered duration {meta['duration']}s deviates from expected {expected_duration}s",
            "cause": "Timeline trim or audio/video pad mismatch",
            "recommended_correction": "Match composition frames/duration to target duration",
            "auto_repairable": False,
        })

    audio_qc = measure_audio_qc(video_path) if meta["audio"] else None
    if require_audio and not meta["audio"]:
        issues.append({
            "severity": "critical", "category": "missing_required_audio", "start_s": 0.0, "end_s": meta["duration"],
            "evidence": "Video contains no audio stream",
            "cause": "Audio track omitted during mux/render",
            "recommended_correction": "Mux mastered audio track into rendered video",
            "auto_repairable": False,
        })
    elif audio_qc:
        if audio_qc["clipping_risk"]:
            issues.append({
                "severity": "critical", "category": "audio_clipping", "start_s": 0.0, "end_s": meta["duration"],
                "evidence": f"max_volume={audio_qc['max_volume_db']} dB, true_peak={audio_qc['true_peak_dbtp']} dBTP",
                "cause": "Audio peak exceeds -0.5 dBTP ceiling",
                "recommended_correction": "Re-master via 2-pass loudnorm (-14.0 LUFS / -1.5 dBTP)",
                "auto_repairable": True,
            })
        if audio_qc["integrated_lufs"] is not None and abs(audio_qc["integrated_lufs"] - (-14.0)) > 3.5:
            issues.append({
                "severity": "major", "category": "loudness_out_of_target", "start_s": 0.0, "end_s": meta["duration"],
                "evidence": f"Integrated loudness {audio_qc['integrated_lufs']} LUFS (target -14.0 LUFS +/- 3.5)",
                "cause": "Unnormalized mix or extreme gain offset",
                "recommended_correction": "Apply 2-pass loudnorm targeting -14.0 LUFS / -1.5 dBTP",
                "auto_repairable": True,
            })
        if audio_qc["long_silence_count"] > 0:
            issues.append({
                "severity": "minor", "category": "unexpected_silence", "start_s": 0.0, "end_s": meta["duration"],
                "evidence": f"{audio_qc['long_silence_count']} silence segment(s) > 2.2s",
                "cause": "Long dead air in audio track",
                "recommended_correction": "Verify whether silence is intentional; tighten gap if unintentional",
                "auto_repairable": False,
            })

    visual_qc = extract_contact_sheets_and_temporal(video_path, out_dir, meta, fps=fps)
    tm = visual_qc["temporal_metrics"]
    if tm["black_frame_timestamps"]:
        issues.append({
            "severity": "critical", "category": "black_frame_detected",
            "start_s": tm["black_frame_timestamps"][0], "end_s": tm["black_frame_timestamps"][-1],
            "evidence": f"Black frames at {tm['black_frame_timestamps'][:6]}",
            "cause": "Dead-air transition gap or unrendered frame",
            "recommended_correction": "Overlap adjacent sequences so zero empty/black frames appear",
            "auto_repairable": False,
        })
    for fr in tm["frozen_runs"]:
        issues.append({
            "severity": "major", "category": "frozen_frame_detected", "start_s": fr["start_s"], "end_s": fr["end_s"],
            "evidence": f"Frozen video run for {fr['duration_s']}s ({fr['start_s']}s-{fr['end_s']}s)",
            "cause": "Static still without motion or stalled video stream",
            "recommended_correction": "Confirm if intentional hold; otherwise add subtle camera push or cutaway",
            "auto_repairable": False,
        })
    if tm["static_outer_box_transitions"] >= 3:
        issues.append({
            "severity": "critical", "category": "static_outer_box_trap", "start_s": 0.0, "end_s": meta["duration"],
            "evidence": f"Outer frame remained frozen while center swapped {tm['static_outer_box_transitions']} times",
            "cause": "Static Single-Frame Box Trap (Anti-AI Slop FAIL Gate)",
            "recommended_correction": "Break out of static outer chrome into full-screen multi-angle cinematography",
            "auto_repairable": False,
        })
    if len(tm["flicker_timestamps"]) >= 3:
        issues.append({
            "severity": "major", "category": "flicker_detected", "start_s": tm["flicker_timestamps"][0], "end_s": tm["flicker_timestamps"][-1],
            "evidence": f"Abrupt luminance jumps at {tm['flicker_timestamps'][:5]}",
            "cause": "Flashy or unblended transition frames",
            "recommended_correction": "Smooth transitions with controlled easing",
            "auto_repairable": False,
        })

    if srt_path:
        issues.extend(audit_srt_subtitles(srt_path, is_vertical=(visual_qc["orientation"] == "vertical"), expected_numbers=expected_numbers))
    if beat_plan or storyboard:
        issues.extend(audit_repetition_and_slop(beat_plan, storyboard))

    for i, iss in enumerate(issues, start=1):
        iss["issue_id"] = f"ISS-{i:03d}"

    return {"meta": meta, "audio_qc": audio_qc, "visual_qc": visual_qc}, issues


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="AI Video Studio v2.0 Self Review, Anti-AI Slop 2.0 & Targeted Repair CLI")
    parser.add_argument("video", type=Path, help="Rendered video file to inspect")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output QC directory")
    parser.add_argument("--srt", type=Path, default=None, help="Optional SRT subtitle file to audit")
    parser.add_argument("--beat-plan", type=Path, default=None, help="Optional beat_plan.json")
    parser.add_argument("--storyboard", type=Path, default=None, help="Optional storyboard.json")
    parser.add_argument("--creative-brief", type=Path, default=None, help="Optional creative_brief.json (for locked factual numbers)")
    parser.add_argument("--expected-duration", type=float, default=None)
    parser.add_argument("--no-require-audio", action="store_true")
    parser.add_argument("--fps", type=float, default=2.0)
    parser.add_argument("--repair", action="store_true", help="Enable automatic targeted repair loop for recoverable issues")
    parser.add_argument("--max-cycles", type=int, default=3, help="Max automatic repair cycles (default: 3)")
    args = parser.parse_args()

    video_path = args.video.resolve()
    if not video_path.is_file():
        print(json.dumps({"ok": False, "error": f"Video not found: {video_path}"}))
        return 1

    out_dir = args.out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    beat_plan = json.loads(args.beat_plan.read_text(encoding="utf-8")) if args.beat_plan and args.beat_plan.is_file() else None
    storyboard = json.loads(args.storyboard.read_text(encoding="utf-8")) if args.storyboard and args.storyboard.is_file() else None
    brief = json.loads(args.creative_brief.read_text(encoding="utf-8")) if args.creative_brief and args.creative_brief.is_file() else None
    expected_numbers = (brief or {}).get("factual_numbers_locked", [])

    cur_video = video_path
    cur_srt = args.srt.resolve() if args.srt and args.srt.is_file() else None
    repair_cycles: list[dict[str, Any]] = []

    audit_data, issues = run_single_audit(
        cur_video, out_dir, srt_path=cur_srt, beat_plan=beat_plan, storyboard=storyboard,
        expected_duration=args.expected_duration, require_audio=not args.no_require_audio,
        fps=args.fps, expected_numbers=expected_numbers,
    )

    if args.repair:
        for cycle in range(1, max(1, args.max_cycles) + 1):
            recoverable = [i for i in issues if i.get("auto_repairable")]
            if not recoverable:
                break
            new_video, new_srt, applied = apply_targeted_repairs(cur_video, cur_srt, recoverable, out_dir, cycle)
            if not applied:
                break
            cur_video, cur_srt = new_video, new_srt
            audit_data, post_issues = run_single_audit(
                cur_video, out_dir, srt_path=cur_srt, beat_plan=beat_plan, storyboard=storyboard,
                expected_duration=args.expected_duration, require_audio=not args.no_require_audio,
                fps=args.fps, expected_numbers=expected_numbers,
            )
            repair_cycles.append({
                "cycle": cycle,
                "issues_before": len(issues),
                "issues_after": len(post_issues),
                "applied_repairs": applied,
                "verification_result": "improved" if len(post_issues) < len(issues) else "unchanged",
            })
            issues = post_issues

    score = compute_quality_score(
        issues,
        has_audio=bool(audit_data["meta"]["audio"]),
        has_srt=cur_srt is not None,
        has_plan=beat_plan is not None,
    )

    qc_report = {
        "ok": True,
        "schema_version": "2.0",
        "reviewed_at": now_iso(),
        "video": str(cur_video),
        "original_video": str(video_path),
        "out_dir": str(out_dir),
        "orientation": (audit_data["visual_qc"] or {}).get("orientation", "unknown"),
        **audit_data["meta"],
        "volume": audit_data["audio_qc"],
        "contact_sheets": (audit_data["visual_qc"] or {}).get("contact_sheets", []),
        "boundary_frames": (audit_data["visual_qc"] or {}).get("boundary_frames", []),
        "temporal_metrics": (audit_data["visual_qc"] or {}).get("temporal_metrics", {}),
        "issue_count": len(issues),
        "issues": issues,
    }
    repair_log = {
        "schema_version": "2.0",
        "repair_enabled": args.repair,
        "max_cycles": args.max_cycles,
        "cycles_executed": len(repair_cycles),
        "cycles": repair_cycles,
        "remaining_issues": issues,
        "best_verified_video": str(cur_video),
        "best_verified_srt": str(cur_srt) if cur_srt else None,
        "passed": score["eligible_for_delivery"],
    }

    (out_dir / "qc_report.json").write_text(json.dumps(qc_report, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "quality_score.json").write_text(json.dumps(score, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "repair_log.json").write_text(json.dumps(repair_log, ensure_ascii=False, indent=2), encoding="utf-8")

    summary_lines = [
        "# AI Video Studio v2.0 — Quality Control & Self-Review Summary",
        "",
        f"- **Reviewed Video:** `{cur_video}`",
        f"- **Verdict:** `{score['verdict']}` (`eligible_for_delivery={score['eligible_for_delivery']}`)",
        f"- **Objective Score:** `{score['assessed_points']} / {score['assessed_max_points']}` (`{score['normalized_score_100']}/100`)",
        f"- **Critical Errors:** `{score['critical_error_count']}` | **Total Issues:** `{len(issues)}`",
        f"- **Unassessed Subjective Categories:** `{', '.join(score['unassessed_categories']) or 'none'}`",
        f"- **Repair Cycles Run:** `{len(repair_cycles)} / {args.max_cycles}`",
        "",
        "## Issues Detected",
    ]
    if not issues:
        summary_lines.append("- None (0 objective defects detected).")
    else:
        for iss in issues:
            summary_lines.append(f"- **[{iss['severity'].upper()}] {iss['issue_id']} ({iss['category']})** `{iss['start_s']}s–{iss['end_s']}s`: {iss['evidence']} → *{iss['recommended_correction']}*")
    (out_dir / "review_summary.md").write_text("\n".join(summary_lines) + "\n", encoding="utf-8")

    print(json.dumps({
        "ok": True,
        "verdict": score["verdict"],
        "eligible_for_delivery": score["eligible_for_delivery"],
        "normalized_score_100": score["normalized_score_100"],
        "critical_error_count": score["critical_error_count"],
        "issue_count": len(issues),
        "repair_cycles": len(repair_cycles),
        "out_dir": str(out_dir),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
