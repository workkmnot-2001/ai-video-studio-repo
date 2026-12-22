#!/usr/bin/env python3
"""Personal Style Memory manager for AI Video Studio v2.0.

Stores approved user, brand, client, project, and platform preferences locally
OUTSIDE the tracked repository (default: %USERPROFILE%\\.gemini\\antigravity\\scratch\\video-studio\\memory\\,
overridable via AI_VIDEO_STUDIO_HOME or --memory-dir).

Strict Resolution Priority (highest -> lowest):
  1. Current explicit user instructions (cli/runtime overrides)
  2. Current project-specific requirements (scope="project")
  3. Current approved brand/client profile (scope="brand" / "client")
  4. Current approved reference profile (external reference_profile.json)
  5. Approved global preferences (scope="global" + optional "platform")
  6. System defaults
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

MEMORY_CATEGORIES = (
    "fonts",
    "typography_scale",
    "subtitle_style",
    "subtitle_position",
    "subtitle_segmentation",
    "colors",
    "color_ratios",
    "brand_assets",
    "motion_preferences",
    "camera_preferences",
    "editing_rhythm",
    "transitions",
    "sound_design",
    "music_characteristics",
    "export_settings",
    "common_revisions",
    "rejected_treatments",
    "approved_treatments",
    "preferred_media_sources",
    "preferred_output_formats",
)

SCOPES = ("global", "platform", "brand", "client", "project", "temporary")

SYSTEM_DEFAULTS: dict[str, Any] = {
    "fonts": ["LINE Seed Sans TH", "IBM Plex Sans Thai", "Prompt", "Anuphan", "Tahoma"],
    "typography_scale": {"headline_px": 72, "subhead_px": 42, "subtitle_size": 18, "mobile_boost_pct": 35},
    "subtitle_style": {
        "one_line": True,
        "font": "LINE Seed Sans TH App",
        "text_color": "#FFFFFF",
        "bg_color": "#0A0C10",
        "bg_alpha": 0.72,
        "round_radius": 0.28,
        "entry_animation": "Pop In",
    },
    "subtitle_position": {"transform_y": -0.64, "locked": True},
    "subtitle_segmentation": {"target_words_th": [4, 5], "max_chars_line": 28, "natural_phrase_break": True},
    "colors": {"background": "#0B0E14", "surface": "#151A24", "text": "#F8FAFC", "accent": "#38BDF8"},
    "color_ratios": {"neutral_pct": 75, "surface_pct": 15, "accent_pct": 10},
    "brand_assets": {},
    "motion_preferences": {"easing": "cubic-bezier(0.22, 1, 0.36, 1)", "anti_slop": True, "stagger_ms": 60},
    "camera_preferences": {"auto_keyframes_capcut": False, "subtle_push_in_scale": 1.05},
    "editing_rhythm": {"semantic_beats": True, "allow_holds": True, "min_beat_s": 1.2, "max_beat_s": 6.5},
    "transitions": {"default": "hard_cut", "overlap_frames": 8, "avoid_repeated_presets": True},
    "sound_design": {"target_lufs": -14.0, "target_tp_dbtp": -1.5, "ducking": True, "avoid_whoosh_spam": True},
    "music_characteristics": {"mood": "context_matched", "fade_out_s": 0.65},
    "export_settings": {"fps": 60, "codec": "h264", "crf": 18, "audio_bitrate": "192k", "sample_rate": 48000},
    "common_revisions": [],
    "rejected_treatments": [
        "static_single_frame_box_trap",
        "fake_flat_css_3d_hardware",
        "generic_ai_dashboard_cards",
        "cheap_neon_glow",
        "whoosh_on_every_cut",
        "duplicate_headline_on_same_frame",
    ],
    "approved_treatments": ["design_first", "real_source_evidence", "clean_negative_space"],
    "preferred_media_sources": ["local_project_assets", "local_media_library", "primary_public_sources"],
    "preferred_output_formats": ["mp4_60fps", "capcut_draft_separate"],
}


def default_studio_home() -> Path:
    env_home = os.environ.get("AI_VIDEO_STUDIO_HOME", "").strip()
    if env_home:
        return Path(env_home).expanduser().resolve()
    return Path.home() / ".gemini" / "antigravity" / "scratch" / "video-studio"


def default_memory_dir() -> Path:
    return default_studio_home() / "memory"


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _safe_slug(name: str) -> str:
    cleaned = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in name.strip().lower()).strip("_")
    return cleaned or "default"


def _store_path(mem_dir: Path) -> Path:
    return mem_dir / "style_memory.json"


def _empty_store() -> dict[str, Any]:
    return {
        "schema_version": "2.0",
        "enabled": True,
        "updated_at": now_iso(),
        "profiles": {
            "global": {"default": {"entries": {}}},
            "platform": {},
            "brand": {},
            "client": {},
            "project": {},
            "temporary": {},
        },
    }


def load_store(mem_dir: Path) -> dict[str, Any]:
    path = _store_path(mem_dir)
    if not path.is_file():
        return _empty_store()
    data = json.loads(path.read_text(encoding="utf-8"))
    for sc in SCOPES:
        data.setdefault("profiles", {}).setdefault(sc, {})
    data.setdefault("enabled", True)
    data.setdefault("schema_version", "2.0")
    return data


def save_store(mem_dir: Path, data: dict[str, Any]) -> Path:
    mem_dir.mkdir(parents=True, exist_ok=True)
    data["updated_at"] = now_iso()
    path = _store_path(mem_dir)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def _deep_merge(base: Any, override: Any) -> Any:
    if isinstance(base, dict) and isinstance(override, dict):
        merged = copy.deepcopy(base)
        for k, v in override.items():
            merged[k] = _deep_merge(merged[k], v) if k in merged else copy.deepcopy(v)
        return merged
    return copy.deepcopy(override)


def set_preference(
    mem_dir: Path,
    scope: str,
    profile_name: str,
    category: str,
    value: Any,
    *,
    source: str = "explicit_user",
    confidence: float = 1.0,
    approved: bool = True,
    note: str = "",
) -> dict[str, Any]:
    if scope not in SCOPES:
        raise ValueError(f"Unsupported scope: {scope}. Expected one of {SCOPES}")
    if category not in MEMORY_CATEGORIES:
        raise ValueError(f"Unsupported category: {category}. Expected one of {MEMORY_CATEGORIES}")
    store = load_store(mem_dir)
    slug = "default" if scope == "global" else _safe_slug(profile_name)
    prof = store["profiles"][scope].setdefault(slug, {"display_name": profile_name, "entries": {}})
    prof["display_name"] = profile_name
    prof["entries"][category] = {
        "value": value,
        "source": source,
        "scope": scope,
        "profile": slug,
        "confidence": max(0.0, min(1.0, float(confidence))),
        "approved": bool(approved),
        "updated_at": now_iso(),
        "note": note,
    }
    save_store(mem_dir, store)
    return prof["entries"][category]


def resolve_preferences(
    mem_dir: Path,
    *,
    brand: str | None = None,
    client: str | None = None,
    project: str | None = None,
    platform: str | None = None,
    reference_profile: dict[str, Any] | None = None,
    explicit_overrides: dict[str, Any] | None = None,
    include_unapproved: bool = False,
) -> dict[str, Any]:
    """Resolve effective preferences strictly following the 6-level priority chain."""
    store = load_store(mem_dir)
    memory_enabled = bool(store.get("enabled", True))
    effective = copy.deepcopy(SYSTEM_DEFAULTS)
    provenance: dict[str, list[dict[str, Any]]] = {k: [{"layer": "system_defaults"}] for k in MEMORY_CATEGORIES}

    def apply_profile(scope_name: str, slug_raw: str | None, layer_label: str) -> None:
        if not memory_enabled or not slug_raw:
            return
        slug = "default" if scope_name == "global" else _safe_slug(slug_raw)
        prof = store["profiles"].get(scope_name, {}).get(slug)
        if not prof:
            return
        for cat, entry in prof.get("entries", {}).items():
            if cat not in MEMORY_CATEGORIES:
                continue
            if not include_unapproved and not entry.get("approved", False):
                continue
            effective[cat] = _deep_merge(effective[cat], entry["value"])
            provenance[cat].append(
                {
                    "layer": layer_label,
                    "scope": scope_name,
                    "profile": slug,
                    "source": entry.get("source"),
                    "confidence": entry.get("confidence"),
                    "updated_at": entry.get("updated_at"),
                }
            )

    # Layer 5 (lowest user layer): Approved global + platform preferences
    apply_profile("global", "default", "5_approved_global")
    apply_profile("platform", platform, "5_approved_platform")

    # Layer 4: Approved reference profile adaptations (if provided)
    if reference_profile:
        ref_map = {
            "colors": reference_profile.get("design_rules", {}).get("palette_override"),
            "editing_rhythm": reference_profile.get("editorial_patterns"),
            "motion_preferences": reference_profile.get("motion_rules"),
            "sound_design": reference_profile.get("sound_rules"),
        }
        for cat, val in ref_map.items():
            if val:
                effective[cat] = _deep_merge(effective[cat], val)
                provenance[cat].append({"layer": "4_reference_profile", "source": reference_profile.get("source", "ref")})

    # Layer 3: Approved brand & client profiles (strictly isolated by profile slug)
    apply_profile("client", client, "3_approved_client")
    apply_profile("brand", brand, "3_approved_brand")

    # Layer 2: Project-specific & temporary requirements
    apply_profile("project", project, "2_project_requirements")
    apply_profile("temporary", project or "session", "2_temporary_override")

    # Layer 1 (highest): Explicit current user instructions ALWAYS win
    if explicit_overrides:
        for cat, val in explicit_overrides.items():
            if cat in MEMORY_CATEGORIES:
                effective[cat] = _deep_merge(effective[cat], val)
                provenance[cat].append({"layer": "1_explicit_user_instructions", "source": "current_turn"})

    return {
        "ok": True,
        "memory_enabled": memory_enabled,
        "memory_dir": str(mem_dir),
        "active_context": {
            "brand": _safe_slug(brand) if brand else None,
            "client": _safe_slug(client) if client else None,
            "project": _safe_slug(project) if project else None,
            "platform": _safe_slug(platform) if platform else None,
            "has_reference": reference_profile is not None,
            "has_explicit_overrides": bool(explicit_overrides),
        },
        "priority_order": [
            "1_explicit_user_instructions",
            "2_project_requirements",
            "3_approved_brand_or_client",
            "4_reference_profile",
            "5_approved_global_or_platform",
            "6_system_defaults",
        ],
        "preferences": effective,
        "provenance": provenance,
    }


def _parse_json_value(raw: str) -> Any:
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="AI Video Studio v2.0 Personal Style Memory CLI")
    parser.add_argument("--memory-dir", type=Path, default=None, help="Override local memory directory")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_inspect = sub.add_parser("inspect", help="Inspect stored memory profiles")
    p_inspect.add_argument("--scope", choices=SCOPES, default=None)
    p_inspect.add_argument("--profile", default=None)

    p_set = sub.add_parser("set", help="Store or update a preference entry")
    p_set.add_argument("--scope", choices=SCOPES, required=True)
    p_set.add_argument("--profile", default="default")
    p_set.add_argument("--category", choices=MEMORY_CATEGORIES, required=True)
    p_set.add_argument("--value", required=True, help="JSON value or plain string")
    p_set.add_argument("--source", default="explicit_user")
    p_set.add_argument("--confidence", type=float, default=1.0)
    p_set.add_argument("--unapproved", action="store_true", help="Store as pending approval (will not auto-apply)")
    p_set.add_argument("--note", default="")

    p_resolve = sub.add_parser("resolve", help="Resolve effective preferences with 6-level priority order")
    p_resolve.add_argument("--brand", default=None)
    p_resolve.add_argument("--client", default=None)
    p_resolve.add_argument("--project", default=None)
    p_resolve.add_argument("--platform", default=None)
    p_resolve.add_argument("--reference-profile", type=Path, default=None)
    p_resolve.add_argument("--override-json", default=None, help="JSON dict of explicit current-turn overrides")
    p_resolve.add_argument("--out", type=Path, default=None)

    p_forget = sub.add_parser("forget", help="Forget a specific category or an entire profile")
    p_forget.add_argument("--scope", choices=SCOPES, required=True)
    p_forget.add_argument("--profile", default="default")
    p_forget.add_argument("--category", default=None)

    p_reset = sub.add_parser("reset", help="Reset all preferences or a single scope")
    p_reset.add_argument("--scope", choices=SCOPES, default=None)

    p_toggle = sub.add_parser("toggle", help="Enable or disable style memory")
    p_toggle.add_argument("--state", choices=("enable", "disable"), required=True)

    p_exp = sub.add_parser("export", help="Export preferences to a JSON file")
    p_exp.add_argument("--out", type=Path, required=True)

    p_imp = sub.add_parser("import", help="Import preferences from a JSON file")
    p_imp.add_argument("--in-file", type=Path, required=True)
    p_imp.add_argument("--merge", action="store_true")

    args = parser.parse_args()
    mem_dir = (args.memory_dir or default_memory_dir()).resolve()

    if args.cmd == "inspect":
        store = load_store(mem_dir)
        if args.scope:
            sc_data = store["profiles"].get(args.scope, {})
            if args.profile:
                slug = "default" if args.scope == "global" else _safe_slug(args.profile)
                out = {"ok": True, "enabled": store["enabled"], "scope": args.scope, "profile": slug, "data": sc_data.get(slug)}
            else:
                out = {"ok": True, "enabled": store["enabled"], "scope": args.scope, "profiles": sc_data}
        else:
            out = {"ok": True, "memory_dir": str(mem_dir), **store}
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "set":
        entry = set_preference(
            mem_dir,
            args.scope,
            args.profile,
            args.category,
            _parse_json_value(args.value),
            source=args.source,
            confidence=args.confidence,
            approved=not args.unapproved,
            note=args.note,
        )
        print(json.dumps({"ok": True, "saved": entry}, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "resolve":
        ref_data = json.loads(args.reference_profile.read_text(encoding="utf-8")) if args.reference_profile and args.reference_profile.is_file() else None
        overrides = json.loads(args.override_json) if args.override_json else None
        res = resolve_preferences(
            mem_dir,
            brand=args.brand,
            client=args.client,
            project=args.project,
            platform=args.platform,
            reference_profile=ref_data,
            explicit_overrides=overrides,
        )
        if args.out:
            args.out.resolve().parent.mkdir(parents=True, exist_ok=True)
            args.out.resolve().write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "forget":
        store = load_store(mem_dir)
        slug = "default" if args.scope == "global" else _safe_slug(args.profile)
        prof = store["profiles"].get(args.scope, {}).get(slug)
        removed = False
        if prof:
            if args.category:
                removed = prof.get("entries", {}).pop(args.category, None) is not None
            else:
                del store["profiles"][args.scope][slug]
                removed = True
            save_store(mem_dir, store)
        print(json.dumps({"ok": True, "removed": removed, "scope": args.scope, "profile": slug, "category": args.category}))
        return 0

    if args.cmd == "reset":
        store = load_store(mem_dir)
        if args.scope:
            store["profiles"][args.scope] = {"default": {"entries": {}}} if args.scope == "global" else {}
        else:
            store = _empty_store()
        save_store(mem_dir, store)
        print(json.dumps({"ok": True, "reset": args.scope or "all"}))
        return 0

    if args.cmd == "toggle":
        store = load_store(mem_dir)
        store["enabled"] = args.state == "enable"
        save_store(mem_dir, store)
        print(json.dumps({"ok": True, "enabled": store["enabled"]}))
        return 0

    if args.cmd == "export":
        store = load_store(mem_dir)
        args.out.resolve().parent.mkdir(parents=True, exist_ok=True)
        args.out.resolve().write_text(json.dumps(store, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({"ok": True, "exported": str(args.out.resolve())}))
        return 0

    if args.cmd == "import":
        incoming = json.loads(args.in_file.read_text(encoding="utf-8"))
        if args.merge:
            store = load_store(mem_dir)
            store = _deep_merge(store, incoming)
        else:
            store = incoming
        save_store(mem_dir, store)
        print(json.dumps({"ok": True, "imported": str(args.in_file.resolve()), "merged": args.merge}))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
