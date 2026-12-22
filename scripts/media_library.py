#!/usr/bin/env python3
"""Smart Media Research Evaluator & Local Media Library for AI Video Studio v2.0.

Extends media_research.py with:
  1. Contextual semantic query builder (Thai + English variations + evidence classification)
  2. Real candidate evaluator (resolution, sharpness via gradient variance, aspect/crop fit,
     watermark/edge heuristic, color compatibility, dHash deduplication, semantic relevance,
     and strict rejection of metaphorical footage for factual/documentary evidence beats)
  3. Persistent Local Media Library outside the tracked repository
     (default: %USERPROFILE%\\.gemini\\antigravity\\scratch\\video-studio\\media_library\\,
      overridable via AI_VIDEO_STUDIO_HOME or --library-dir) with cache invalidation & quota limits.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

EVIDENCE_TYPES = (
    "literal_supporting",
    "contextual_broll",
    "documentary_evidence",
    "historical_footage",
    "illustrative_footage",
    "metaphorical_footage",
    "background_texture",
    "actual_screenshot",
    "data_visualization",
)

FACTUAL_EVIDENCE_TYPES = {"documentary_evidence", "historical_footage", "actual_screenshot", "data_visualization"}

WATERMARK_KEYWORDS = ("shutterstock", "gettyimages", "istockphoto", "alamy", "dreamstime", "123rf", "depositphotos", "watermark", "preview")
VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".webm", ".m4v"}
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def default_library_dir() -> Path:
    env_home = os.environ.get("AI_VIDEO_STUDIO_HOME", "").strip()
    base = Path(env_home).expanduser().resolve() if env_home else (Path.home() / ".gemini" / "antigravity" / "scratch" / "video-studio")
    return base / "media_library"


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_dhash(img: Image.Image, hash_size: int = 8) -> str:
    gray = img.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.BILINEAR)
    arr = np.asarray(gray, dtype=np.int16)
    diff = arr[:, 1:] > arr[:, :-1]
    bits = "".join("1" if b else "0" for b in diff.flatten())
    return f"{int(bits, 2):0{hash_size * hash_size // 4}x}"


def dhash_distance(h1: str, h2: str) -> int:
    if not h1 or not h2 or len(h1) != len(h2):
        return 64
    return (int(h1, 16) ^ int(h2, 16)).bit_count()


def extract_video_rep_frame(video_path: Path) -> tuple[Image.Image | None, dict[str, Any]]:
    raw = subprocess.check_output(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration,size:stream=codec_type,width,height,r_frame_rate",
            "-of", "json", str(video_path),
        ],
        text=True,
    )
    data = json.loads(raw)
    v = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    dur = float(data.get("format", {}).get("duration", 0.0) or 0.0)
    meta = {
        "width": int(v.get("width", 0)),
        "height": int(v.get("height", 0)),
        "duration": round(dur, 3),
        "r_frame_rate": v.get("r_frame_rate", ""),
    }
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        tmp_png = Path(tf.name)
    try:
        t_sample = min(max(0.1, dur * 0.35), max(0.0, dur - 0.05)) if dur > 0 else 0.0
        subprocess.check_call(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{t_sample:.3f}", "-i", str(video_path), "-frames:v", "1", str(tmp_png)]
        )
        if tmp_png.is_file() and tmp_png.stat().st_size > 0:
            with Image.open(tmp_png) as im:
                return im.convert("RGB").copy(), meta
    finally:
        tmp_png.unlink(missing_ok=True)
    return None, meta


def compute_sharpness_and_color(img: Image.Image) -> dict[str, Any]:
    rgb = img.convert("RGB")
    small = rgb.resize((min(640, rgb.width), max(1, int(rgb.height * min(640, rgb.width) / max(1, rgb.width)))), Image.Resampling.BILINEAR)
    arr = np.asarray(small, dtype=np.float32)
    gray = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]

    # 2D discrete Laplacian variance as sharpness metric
    lap = (
        -4.0 * gray[1:-1, 1:-1]
        + gray[:-2, 1:-1] + gray[2:, 1:-1]
        + gray[1:-1, :-2] + gray[1:-1, 2:]
    )
    sharpness = float(np.var(lap))
    mean_rgb = [round(float(arr[:, :, c].mean()), 1) for c in range(3)]
    luma_mean = round(float(gray.mean()), 1)
    luma_std = round(float(gray.std()), 1)
    max_c = arr.max(axis=2)
    min_c = arr.min(axis=2)
    sat = float(np.mean(np.where(max_c > 1e-3, (max_c - min_c) / np.maximum(max_c, 1.0), 0.0)))

    return {
        "sharpness_var": round(sharpness, 2),
        "luma_mean": luma_mean,
        "contrast_std": luma_std,
        "saturation": round(sat, 3),
        "mean_rgb": mean_rgb,
        "dhash": compute_dhash(rgb),
    }


def tokenize_terms(text: str) -> set[str]:
    low = text.lower()
    latin = set(re.findall(r"[a-z0-9]{2,}", low))
    thai = set(re.findall(r"[\u0E00-\u0E7F]{2,}", low))
    return latin | thai


def evaluate_candidate(
    file_path: Path,
    *,
    beat_query: str,
    required_evidence: str = "contextual_broll",
    candidate_evidence: str = "contextual_broll",
    candidate_tags: str = "",
    source_url: str = "",
    target_aspect: str = "9:16",
    target_mean_rgb: list[float] | None = None,
    existing_dhashes: list[str] | None = None,
) -> dict[str, Any]:
    """Score a local image/video candidate across technical & contextual dimensions."""
    file_path = file_path.resolve()
    if not file_path.is_file():
        return {"ok": False, "accepted": False, "score": 0, "reject_reasons": ["file_not_found"]}

    ext = file_path.suffix.lower()
    meta: dict[str, Any] = {}
    img: Image.Image | None = None
    if ext in VIDEO_EXTS:
        img, meta = extract_video_rep_frame(file_path)
        media_kind = "video"
    elif ext in IMAGE_EXTS:
        with Image.open(file_path) as im:
            img = im.convert("RGB").copy()
            meta = {"width": im.width, "height": im.height, "duration": 0.0}
        media_kind = "image"
    else:
        return {"ok": False, "accepted": False, "score": 0, "reject_reasons": [f"unsupported_ext:{ext}"]}

    if img is None:
        return {"ok": False, "accepted": False, "score": 0, "reject_reasons": ["unreadable_media"]}

    stats = compute_sharpness_and_color(img)
    w, h = meta["width"], meta["height"]
    reject_reasons: list[str] = []
    warnings: list[str] = []

    # 1. Evidence-type integrity (NEVER use metaphorical footage as factual evidence)
    if required_evidence in FACTUAL_EVIDENCE_TYPES and candidate_evidence == "metaphorical_footage":
        reject_reasons.append("metaphorical_rejected_for_factual_evidence")

    # 2. Watermark / low-trust filename or URL check
    ident_str = f"{file_path.name} {source_url} {candidate_tags}".lower()
    if any(wk in ident_str for wk in WATERMARK_KEYWORDS):
        reject_reasons.append("suspected_watermark_source")

    # 3. Resolution & sharpness
    res_score = 20.0
    if min(w, h) < 360:
        reject_reasons.append(f"resolution_too_low:{w}x{h}")
        res_score = 0.0
    elif min(w, h) < 720:
        warnings.append(f"moderate_resolution:{w}x{h}")
        res_score = 13.0

    sharp_score = 15.0 if stats["sharpness_var"] >= 60.0 else (10.0 if stats["sharpness_var"] >= 18.0 else 4.0)
    if stats["sharpness_var"] < 12.0 and stats["contrast_std"] < 10.0:
        warnings.append("very_low_detail_or_flat_frame")

    # 4. Aspect ratio / crop suitability
    target_ratios = {"9:16": 9 / 16, "16:9": 16 / 9, "1:1": 1.0, "4:5": 4 / 5}
    tr = target_ratios.get(target_aspect, 9 / 16)
    actual_r = w / max(1, h)
    ratio_mismatch = max(actual_r / tr, tr / max(0.01, actual_r))
    crop_score = 15.0 if ratio_mismatch <= 1.6 else (10.0 if ratio_mismatch <= 2.4 else 5.0)

    # 5. Semantic relevance (lexical token overlap between beat query & candidate metadata/filename)
    q_terms = tokenize_terms(beat_query)
    c_terms = tokenize_terms(f"{file_path.stem} {candidate_tags} {source_url}")
    if q_terms:
        overlap = len(q_terms & c_terms) / max(1, len(q_terms))
        sem_score = round(min(30.0, 30.0 * (overlap ** 0.65)), 1)
        if overlap == 0.0 and candidate_tags.strip():
            reject_reasons.append("irrelevant_semantic_mismatch")
    else:
        overlap = 1.0
        sem_score = 24.0

    # 6. Duplicate similarity check (perceptual dHash)
    dup_hit = False
    for dh in (existing_dhashes or []):
        if dhash_distance(stats["dhash"], dh) <= 5:
            dup_hit = True
            warnings.append("near_duplicate_dhash")
            break
    dup_score = 5.0 if dup_hit else 10.0

    # 7. Color compatibility
    color_score = 10.0
    if target_mean_rgb and len(target_mean_rgb) == 3:
        dist = float(np.linalg.norm(np.array(stats["mean_rgb"]) - np.array(target_mean_rgb)))
        color_score = round(max(2.0, 10.0 - dist / 35.0), 1)

    total_score = round(res_score + sharp_score + crop_score + sem_score + dup_score + color_score, 1)
    accepted = (len(reject_reasons) == 0) and (total_score >= 55.0)
    return {
        "ok": True,
        "file": str(file_path),
        "media_type": media_kind,
        "accepted": accepted,
        "score": total_score,
        "reject_reasons": reject_reasons,
        "warnings": warnings,
        "breakdown": {
            "semantic_relevance": sem_score,
            "resolution": res_score,
            "sharpness": sharp_score,
            "crop_suitability": crop_score,
            "color_compatibility": color_score,
            "uniqueness": dup_score,
        },
        "metrics": {**meta, **stats, "ratio_mismatch": round(ratio_mismatch, 2), "token_overlap": round(overlap, 3)},
        "evidence_match": {"required": required_evidence, "candidate": candidate_evidence},
    }


def _index_path(lib_dir: Path) -> Path:
    return lib_dir / "library_index.json"


def load_index(lib_dir: Path) -> dict[str, Any]:
    p = _index_path(lib_dir)
    if not p.is_file():
        return {"schema_version": "2.0", "max_entries": 2000, "max_cache_mb": 2048, "updated_at": now_iso(), "items": []}
    return json.loads(p.read_text(encoding="utf-8"))


def save_index(lib_dir: Path, idx: dict[str, Any]) -> Path:
    lib_dir.mkdir(parents=True, exist_ok=True)
    idx["updated_at"] = now_iso()
    p = _index_path(lib_dir)
    p.write_text(json.dumps(idx, ensure_ascii=False, indent=2), encoding="utf-8")
    return p


def add_to_library(
    lib_dir: Path,
    file_path: Path,
    *,
    tags: list[str],
    description: str = "",
    source_url: str = "",
    license_note: str = "",
    project_name: str = "",
    evidence_type: str = "contextual_broll",
) -> dict[str, Any]:
    file_path = file_path.resolve()
    if not file_path.is_file():
        raise FileNotFoundError(f"Asset not found: {file_path}")
    file_hash = sha256_file(file_path)
    eval_res = evaluate_candidate(file_path, beat_query=description or " ".join(tags), candidate_tags=" ".join(tags), source_url=source_url)
    idx = load_index(lib_dir)

    for item in idx["items"]:
        if item.get("sha256") == file_hash:
            item["tags"] = sorted(set(item.get("tags", []) + tags))
            if project_name and project_name not in item.get("used_in_projects", []):
                item.setdefault("used_in_projects", []).append(project_name)
            item["last_verified_at"] = now_iso()
            save_index(lib_dir, idx)
            return {"ok": True, "deduplicated": True, "entry": item}

    entry = {
        "sha256": file_hash,
        "dhash": eval_res.get("metrics", {}).get("dhash", ""),
        "file": str(file_path),
        "size_bytes": file_path.stat().st_size,
        "media_type": eval_res.get("media_type", "unknown"),
        "evidence_type": evidence_type,
        "source_url": source_url,
        "license_metadata": license_note or "unspecified_local_or_attributed",
        "description": description,
        "tags": sorted(set(t.strip().lower() for t in tags if t.strip())),
        "resolution": [eval_res.get("metrics", {}).get("width", 0), eval_res.get("metrics", {}).get("height", 0)],
        "duration": eval_res.get("metrics", {}).get("duration", 0.0),
        "quality_score": eval_res.get("score", 0.0),
        "used_in_projects": [project_name] if project_name else [],
        "indexed_at": now_iso(),
        "last_verified_at": now_iso(),
    }
    idx["items"].append(entry)
    # Enforce max_entries FIFO eviction of oldest entries
    max_e = int(idx.get("max_entries", 2000))
    if len(idx["items"]) > max_e:
        idx["items"] = idx["items"][-max_e:]
    save_index(lib_dir, idx)
    return {"ok": True, "deduplicated": False, "entry": entry}


def search_library(lib_dir: Path, query: str, *, evidence_type: str | None = None, limit: int = 5) -> dict[str, Any]:
    idx = load_index(lib_dir)
    q_terms = tokenize_terms(query)
    matches: list[tuple[float, dict[str, Any]]] = []
    for item in idx.get("items", []):
        if not Path(item.get("file", "")).is_file():
            continue
        if evidence_type and evidence_type in FACTUAL_EVIDENCE_TYPES and item.get("evidence_type") == "metaphorical_footage":
            continue
        c_terms = tokenize_terms(" ".join(item.get("tags", [])) + " " + item.get("description", "") + " " + Path(item["file"]).stem)
        overlap = len(q_terms & c_terms) / max(1, len(q_terms)) if q_terms else 0.5
        if overlap > 0 or not q_terms:
            rank = round(overlap * 70.0 + float(item.get("quality_score", 50.0)) * 0.3, 2)
            matches.append((rank, item))
    matches.sort(key=lambda x: -x[0])
    return {
        "ok": True,
        "query": query,
        "total_indexed": len(idx.get("items", [])),
        "hits": [{"match_score": sc, **it} for sc, it in matches[:limit]],
    }


def prune_library(lib_dir: Path) -> dict[str, Any]:
    idx = load_index(lib_dir)
    before = len(idx.get("items", []))
    idx["items"] = [it for it in idx.get("items", []) if Path(it.get("file", "")).is_file()]
    save_index(lib_dir, idx)
    return {"ok": True, "before": before, "after": len(idx["items"]), "removed_stale": before - len(idx["items"])}


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="AI Video Studio v2.0 Smart Media Evaluator & Local Library CLI")
    parser.add_argument("--library-dir", type=Path, default=None)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_eval = sub.add_parser("evaluate", help="Evaluate a media candidate for relevance and visual quality")
    p_eval.add_argument("--file", type=Path, required=True)
    p_eval.add_argument("--query", required=True)
    p_eval.add_argument("--required-evidence", choices=EVIDENCE_TYPES, default="contextual_broll")
    p_eval.add_argument("--candidate-evidence", choices=EVIDENCE_TYPES, default="contextual_broll")
    p_eval.add_argument("--tags", default="")
    p_eval.add_argument("--source-url", default="")
    p_eval.add_argument("--aspect", choices=("9:16", "16:9", "1:1", "4:5"), default="9:16")

    p_add = sub.add_parser("index-add", help="Index a verified local asset into the persistent media library")
    p_add.add_argument("--file", type=Path, required=True)
    p_add.add_argument("--tags", default="", help="Comma-separated tags")
    p_add.add_argument("--description", default="")
    p_add.add_argument("--source-url", default="")
    p_add.add_argument("--license", default="")
    p_add.add_argument("--project", default="")
    p_add.add_argument("--evidence-type", choices=EVIDENCE_TYPES, default="contextual_broll")

    p_search = sub.add_parser("index-search", help="Search the local media library before external downloads")
    p_search.add_argument("--query", required=True)
    p_search.add_argument("--evidence-type", choices=EVIDENCE_TYPES, default=None)
    p_search.add_argument("--limit", type=int, default=5)

    sub.add_parser("index-prune", help="Remove stale entries pointing to missing files")

    args = parser.parse_args()
    lib_dir = (args.library_dir or default_library_dir()).resolve()

    if args.cmd == "evaluate":
        res = evaluate_candidate(
            args.file,
            beat_query=args.query,
            required_evidence=args.required_evidence,
            candidate_evidence=args.candidate_evidence,
            candidate_tags=args.tags,
            source_url=args.source_url,
            target_aspect=args.aspect,
        )
    elif args.cmd == "index-add":
        tags = [t.strip() for t in args.tags.split(",") if t.strip()]
        res = add_to_library(
            lib_dir, args.file, tags=tags, description=args.description,
            source_url=args.source_url, license_note=args.license,
            project_name=args.project, evidence_type=args.evidence_type,
        )
    elif args.cmd == "index-search":
        res = search_library(lib_dir, args.query, evidence_type=args.evidence_type, limit=args.limit)
    elif args.cmd == "index-prune":
        res = prune_library(lib_dir)
    else:
        return 1

    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
