#!/usr/bin/env python3
"""Creative Director & Semantic Beat Planner for AI Video Studio v2.0.

Transforms a transcript JSON / SRT / raw script + optional creative brief inputs +
resolved style preferences + optional reference profile into structured editorial artifacts:
  - creative_brief.json
  - beat_plan.json        (meaning-driven semantic beats, never equal-interval slicing)
  - storyboard.json       (visual focal points, anti-slop justifications, camera & transitions)
  - visual_direction.json (palette, typography, Thai subtitle rules, layout variety policy)
  - edit_decisions.json   (human editorial judgment audit + intentional restraint flags)
  - project_manifest.json (versioned resumable pipeline state)

Supports Thai & English text, numerical fact extraction, natural Thai subtitle segmentation
(combining-mark safe), quality modes (FAST | BALANCED | PROFESSIONAL), and workflow routing.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Thai Unicode combining characters (vowels above/below + tone marks + diacritics)
THAI_COMBINING_RE = re.compile(r"[\u0E31\u0E34-\u0E3A\u0E47-\u0E4E]")
THAI_CHAR_RE = re.compile(r"[\u0E00-\u0E7F]")
NUMBER_FACT_RE = re.compile(
    r"(?:(?:\$|฿|€|£)\s?\d[\d,.]*(?:\s?(?:ล้าน|พัน|แสน|หมื่น|บาท|%|K|M|B))?|"
    r"\d[\d,.]*\s?(?:%|เปอร์เซ็นต์|บาท|ดอลลาร์|ล้าน|พัน|แสน|หมื่น|ตารางเมตร|ตร\.?ม\.?|ตรม\.?|sqm|ปี|เดือน|วัน|เท่า|x|FPS|fps|LUFS|dB))",
    re.IGNORECASE,
)

CONTENT_CLASSIFIERS: dict[str, tuple[str, ...]] = {
    "trading_analysis": ("เทรด", "กราฟ", "พอร์ต", "แนวรับ", "แนวต้าน", "ทองคำ", "xauusd", "forex", "หุ้น", "คริปโต", "btc", "stop loss", "tp", "กำไร", "เก็งกำไร"),
    "financial_education": ("การเงิน", "ลงทุน", "ดอกเบี้ย", "เงินเฟ้อ", "ออมเงิน", "ภาษี", "กองทุน", "หนี้", "asset", "finance", "invest", "compound"),
    "office_rental": ("ออฟฟิศ", "สำนักงาน", "ให้เช่า", "ตารางเมตร", "ตร.ม", "co-working", "office", "workspace", "เช่าพื้นที่", "ทำเล", "bts", "mrt"),
    "real_estate": ("คอนโด", "บ้าน", "ที่ดิน", "อสังหา", "real estate", "property", "โครงการ", "ห้องนอน"),
    "news": ("ข่าว", "ล่าสุด", "ประกาศ", "รายงาน", "breaking", "news", "อัปเดต", "รัฐบาล", "เปิดตัว"),
    "documentary": ("สารคดี", "ประวัติศาสตร์", "เบื้องหลัง", "documentary", "history", "investigation", "ความจริง"),
    "interview": ("สัมภาษณ์", "แขกรับเชิญ", "interview", "speaker 2", "ถามว่า", "พิธีกร"),
    "testimonial": ("รีวิวจากลูกค้า", "ประสบการณ์จริง", "ลูกค้า", "testimonial", "ใช้จริง", "ประทับใจ"),
    "podcast": ("พอดแคสต์", "podcast", "ep.", "ตอนที่", "คุยกัน"),
    "product_advertisement": ("สั่งซื้อ", "โปรโมชัน", "ส่วนลด", "ลดราคา", "สินค้า", "product", "shop now", "limited"),
    "commercial": ("แบรนด์", "แคมเปญ", "commercial", "brand film", "โฆษณา"),
    "corporate_content": ("องค์กร", "บริษัท", "วิสัยทัศน์", "corporate", "company profile", "b2b"),
    "educational_content": ("สอน", "วิธี", "ขั้นตอน", "เคล็ดลับ", "tutorial", "how to", "guide", "เรียนรู้", "อธิบาย", "3 ข้อ", "5 ข้อ"),
    "personal_branding": ("ตัวตน", "แนวคิด", "ชีวิต", "บทเรียน", "personal brand", "founder", "creator"),
    "meme_and_comedy": ("ฮา", "ตลก", "มีม", "meme", "comedy", "ขำ", "ปั่น"),
    "cinematic_storytelling": ("เรื่องเล่า", "ภาพยนตร์", "cinematic", "storytelling", "การเดินทาง", "อารมณ์"),
    "social_media_promotion": ("ติดตาม", "กดไลก์", "คอมเมนต์", "โปรโมต", "reels", "tiktok", "shorts"),
    "short_form_entertainment": ("บันเทิง", "สนุก", "challenge", "vlog", "entertainment"),
}

CATEGORY_DIRECTION: dict[str, dict[str, Any]] = {
    "trading_analysis": {
        "tone": "sharp, credible, analytical",
        "visual_direction": "Real chart footage & crisp metric callouts; zero fake dashboard clutter; clean dark contrast.",
        "camera_language": "Steady talking-head framing with deliberate punch-in only on thesis/risk numbers.",
        "motion_language": "Crisp cubic-out reveals, restrained highlight wipes, zero bouncy toy animations.",
        "sound_direction": "Low-profile rhythmic bed ducked under voice; subtle clicks only on real chart markers.",
        "avoid": ["fake_trading_dashboards", "random_green_arrows", "overused_cash_register_sfx"],
    },
    "financial_education": {
        "tone": "clear, trustworthy, structured",
        "visual_direction": "Editorial typography with factual numeric comparisons and clean negative space.",
        "camera_language": "Calm framing; let speaker hold eye contact on core lessons.",
        "motion_language": "Smooth editorial masks and step-by-step diagrams synchronized to spoken clauses.",
        "sound_direction": "Warm minimal underscore, natural pauses, soft transition accents.",
        "avoid": ["generic_neon_infographics", "floating_random_icons", "fabricated_returns"],
    },
    "office_rental": {
        "tone": "modern, welcoming, spacious, business-ready",
        "visual_direction": "Full-bleed real interior space, natural light, architectural framing, subtle location & area badges.",
        "camera_language": "Smooth slow dolly/push-in showcasing room depth and transit convenience.",
        "motion_language": "Clean architectural line reveals, refined minimal lower-thirds with exact sqm & price.",
        "sound_direction": "Refined contemporary ambient groove, clean voice clarity, zero aggressive bass hits.",
        "avoid": ["cluttered_price_stickers", "cheap_flashy_transitions", "cramped_split_boxes"],
    },
    "interview": {
        "tone": "authentic, conversational, human",
        "visual_direction": "Respect speaker presence; minimal lower-third speaker IDs on first appearance; cutaways only for concrete evidence.",
        "camera_language": "Natural speaker coverage, clean hard cuts on speaker turns, gentle reframing only if single-cam.",
        "motion_language": "Minimalist lower-thirds; zero distracting motion during emotional statements.",
        "sound_direction": "Natural room tone continuity, dialogue-first loudness, very subtle underscore or none.",
        "avoid": ["heavy_motion_graphics_over_dialogue", "whoosh_on_speaker_cuts", "forced_b_roll"],
    },
    "cinematic_storytelling": {
        "tone": "evocative, deliberate, atmospheric",
        "visual_direction": "Full-bleed imagery, motivated lighting/contrast, strong composition, generous holds.",
        "camera_language": "Controlled dolly/push-in, match cuts, intentional stillness.",
        "motion_language": "Kinetic title sequence with wide tracking and slow eased reveals; no clutter.",
        "sound_direction": "Layered ambience, purposeful silence before emotional turns, dynamic musical arc.",
        "avoid": ["social_meme_popups", "bouncing_captions", "template_cards"],
    },
    "educational_content": {
        "tone": "engaging, lucid, practical",
        "visual_direction": "One clear concept per beat: real UI/examples or clean editorial graphic supporting the spoken point.",
        "camera_language": "Clean framing with purposeful zoom-ins when demonstrating concrete steps.",
        "motion_language": "Staggered concept reveals timed to spoken emphasis; avoid identical templates across steps.",
        "sound_direction": "Clean voiceover, subtle ducked underscore, sparse UI/step confirmations.",
        "avoid": ["powerpoint_bullet_dumps", "full_screen_text_every_sentence", "static_box_trap"],
    },
}

DEFAULT_DIRECTION = {
    "tone": "clear, intentional, modern editorial",
    "visual_direction": "Design-first composition with one dominant focal point per beat and generous negative space.",
    "camera_language": "Natural framing; motivated push-in or clean hard cuts matching speech rhythm.",
    "motion_language": "Purposeful eased motion supporting comprehension; never animate for decoration.",
    "sound_direction": "Dialogue-first mix at -14 LUFS / -1.5 dBTP with natural silence and sparse SFX.",
    "avoid": ["static_single_frame_box_trap", "generic_ai_cards", "cheap_neon_glow", "whoosh_spam"],
}

WORKFLOW_ROUTES: dict[str, tuple[str, ...]] = {
    "subtitle_only": ("ซับ", "subtitle", "คำบรรยาย", "srt", "แก้ซับ"),
    "audio_mastering": ("เสียง", "audio", "lufs", "มิกซ์", "ducking", "sfx", "เพลงประกอบ"),
    "media_research": ("หาภาพ", "หาข่าว", "b-roll", "media research", "แคปข่าว"),
    "reference_analysis": ("วิเคราะห์คลิป", "แกะสไตล์", "reference", "ref"),
    "capcut_upgrade": ("capcut", "draft", "ดราฟต์", "elements_video_kit"),
    "quality_review": ("ตรวจงาน", "qc", "review", "เช็กเฟรม", "audit"),
    "targeted_repair": ("แก้งาน", "revision", "v2", "แก้ช่วง", "changed-beats"),
    "motion_graphics": ("motion", "intro", "title", "อินโทร", "กราฟิก", "remotion", "hyperframes"),
    "long_to_short": ("ตัดสั้น", "long to short", "ไฮไลต์", "highlights", "shorts จากคลิปยาว"),
}


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def detect_workflow_route(user_request: str) -> dict[str, Any]:
    low = user_request.lower()
    matched: list[str] = []
    for route, kws in WORKFLOW_ROUTES.items():
        if any(kw in low for kw in kws):
            matched.append(route)
    if not matched or len(matched) >= 3:
        primary = "full_production"
    elif len(matched) == 1:
        primary = matched[0]
    else:
        primary = "capcut_upgrade" if "capcut_upgrade" in matched else matched[0]
    return {
        "primary_route": primary,
        "matched_capabilities": matched or ["full_production"],
        "skip_expensive_stages": primary in ("subtitle_only", "audio_mastering", "quality_review", "media_research"),
    }


def classify_content(text: str, explicit_category: str | None = None) -> dict[str, Any]:
    if explicit_category:
        return {"primary": explicit_category, "secondary": [], "confidence": 1.0, "matched_signals": ["explicit"]}
    low = text.lower()
    scores: list[tuple[int, str, list[str]]] = []
    for cat, kws in CONTENT_CLASSIFIERS.items():
        hits = [kw for kw in kws if kw in low]
        if hits:
            scores.append((len(hits), cat, hits))
    scores.sort(key=lambda x: (-x[0], x[1]))
    if not scores:
        return {"primary": "educational_content", "secondary": [], "confidence": 0.45, "matched_signals": []}
    top_count, top_cat, top_hits = scores[0]
    secondary = [c for _, c, _ in scores[1:3]]
    conf = min(0.95, 0.55 + 0.1 * top_count)
    return {"primary": top_cat, "secondary": secondary, "confidence": round(conf, 2), "matched_signals": top_hits}


def extract_factual_numbers(text: str) -> list[str]:
    found = [m.group(0).strip() for m in NUMBER_FACT_RE.finditer(text)]
    seen: set[str] = set()
    uniq: list[str] = []
    for item in found:
        if item not in seen:
            seen.add(item)
            uniq.append(item)
    return uniq


def validate_thai_text(text: str) -> dict[str, Any]:
    """Check for orphaned Thai combining marks, broken sequences, or unsupported glyphs."""
    issues: list[str] = []
    if text and THAI_COMBINING_RE.match(text[0]):
        issues.append("leading_orphaned_combining_mark")
    for idx in range(1, len(text)):
        ch = text[idx]
        prev = text[idx - 1]
        if THAI_COMBINING_RE.match(ch) and prev.isspace():
            issues.append(f"orphaned_combining_mark_after_space_at_{idx}")
        if ch in ("\u2192", "\u26a0", "\u2713"):
            issues.append(f"risky_glyph_for_line_seed_th_at_{idx}:{ch}")
    return {"ok": len(issues) == 0, "issues": issues, "has_thai": bool(THAI_CHAR_RE.search(text))}


def segment_thai_subtitle(text: str, max_chars: int = 28) -> list[str]:
    """Segment Thai/mixed caption text into readable 1-line chunks without splitting combining marks."""
    clean = re.sub(r"\s+", " ", text.strip())
    if not clean:
        return []
    if len(clean) <= max_chars:
        return [clean]

    # Prefer natural clause breaks (spaces, commas, Thai conjunctions)
    tokens = clean.split(" ")
    if len(tokens) > 1:
        lines: list[str] = []
        cur = ""
        for tok in tokens:
            candidate = f"{cur} {tok}".strip() if cur else tok
            if len(candidate) <= max_chars or not cur:
                cur = candidate
            else:
                lines.append(cur)
                cur = tok
        if cur:
            lines.append(cur)
        # If any line still exceeds max_chars (unspaced Thai), split safely on base characters
        final: list[str] = []
        for ln in lines:
            if len(ln) <= max_chars:
                final.append(ln)
            else:
                final.extend(_safe_char_split_thai(ln, max_chars))
        return final
    return _safe_char_split_thai(clean, max_chars)


def _safe_char_split_thai(text: str, max_chars: int) -> list[str]:
    clusters: list[str] = []
    for ch in text:
        if clusters and THAI_COMBINING_RE.match(ch):
            clusters[-1] += ch
        else:
            clusters.append(ch)
    chunks: list[str] = []
    cur = ""
    for cl in clusters:
        if len(cur) + len(cl) <= max_chars or not cur:
            cur += cl
        else:
            chunks.append(cur.strip())
            cur = cl
    if cur:
        chunks.append(cur.strip())
    return chunks


def parse_srt(srt_path: Path) -> list[dict[str, Any]]:
    raw = srt_path.read_text(encoding="utf-8", errors="replace")
    blocks = re.split(r"\r?\n\r?\n+", raw.strip())
    segments: list[dict[str, Any]] = []
    ts_re = re.compile(r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})[,.](\d{3})")
    for blk in blocks:
        lines = [ln.strip() for ln in blk.splitlines() if ln.strip()]
        if len(lines) < 2:
            continue
        m = ts_re.search(lines[1] if len(lines) >= 3 and lines[0].isdigit() else lines[0])
        if not m:
            continue
        vals = [int(x) for x in m.groups()]
        st = vals[0] * 3600 + vals[1] * 60 + vals[2] + vals[3] / 1000.0
        en = vals[4] * 3600 + vals[5] * 60 + vals[6] + vals[7] / 1000.0
        text_lines = lines[2:] if len(lines) >= 3 and lines[0].isdigit() else lines[1:]
        segments.append({"start": round(st, 3), "end": round(en, 3), "text": " ".join(text_lines).strip(), "words": []})
    return segments


def load_segments(transcript_path: Path | None, srt_path: Path | None, script_text: str | None) -> list[dict[str, Any]]:
    if transcript_path and transcript_path.is_file():
        data = json.loads(transcript_path.read_text(encoding="utf-8"))
        segs = data.get("segments", [])
        if segs:
            return segs
    if srt_path and srt_path.is_file():
        return parse_srt(srt_path)
    if script_text and script_text.strip():
        # Protect common Thai abbreviations (e.g. ตร.ม., พ.ศ., ค.ศ.) and decimal points before sentence splitting
        protected = script_text.strip().replace("ตร.ม.", "ตร__DOT__ม__DOT__")
        clauses = [
            c.replace("__DOT__", ".").strip()
            for c in re.split(r"(?<!\d)[.!?]+(?:\s+|$)|\n+", protected)
            if c.strip()
        ]
        segs = []
        t = 0.0
        for cl in clauses:
            dur = max(1.6, min(5.5, round(len(cl) * 0.085, 2)))
            segs.append({"start": round(t, 3), "end": round(t + dur, 3), "text": cl, "words": []})
            t += dur + 0.12
        return segs
    return []


def build_semantic_beats(
    segments: list[dict[str, Any]],
    category: str,
    *,
    has_talking_head: bool = False,
    minimal_motion: bool = False,
    multi_speaker: bool = False,
    local_assets: list[str] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Group transcript segments into meaning-driven editorial beats (NOT fixed-interval slices)."""
    local_assets = local_assets or []
    if not segments:
        return [], [], []

    # Step 1: Merge closely spaced micro-fragments into semantic ideas based on pauses & clause length
    grouped: list[dict[str, Any]] = []
    for seg in segments:
        txt = seg.get("text", "").strip()
        if not txt:
            continue
        st = float(seg.get("start", 0.0))
        en = float(seg.get("end", st + 1.5))
        speaker = seg.get("speaker")
        if not grouped:
            grouped.append({"start": st, "end": en, "texts": [txt], "speaker": speaker})
            continue
        prev = grouped[-1]
        pause_gap = max(0.0, st - prev["end"])
        prev_dur = prev["end"] - prev["start"]
        speaker_changed = bool(speaker and prev.get("speaker") and speaker != prev.get("speaker"))
        has_numbers = bool(extract_factual_numbers(txt))
        should_split = (
            speaker_changed
            or pause_gap >= 0.42
            or (prev_dur >= 3.2 and len(" ".join(prev["texts"])) >= 45)
            or (has_numbers and prev_dur >= 1.8)
            or (prev_dur + (en - st) > 6.5)
        )
        if should_split:
            grouped.append({"start": st, "end": en, "texts": [txt], "speaker": speaker})
        else:
            prev["end"] = en
            prev["texts"].append(txt)

    beats: list[dict[str, Any]] = []
    storyboard: list[dict[str, Any]] = []
    decisions: list[dict[str, Any]] = []
    total = len(grouped)

    for idx, g in enumerate(grouped):
        beat_id = f"beat_{idx + 1:02d}"
        text = " ".join(g["texts"]).strip()
        dur = round(max(0.4, g["end"] - g["start"]), 3)
        numbers = extract_factual_numbers(text)

        # Narrative role by position & content
        if idx == 0:
            role = "hook"
            emotion = "curiosity_and_attention"
        elif idx == total - 1 and total > 1:
            role = "payoff_or_cta"
            emotion = "resolution_and_clarity"
        elif numbers:
            role = "evidence_or_proof"
            emotion = "credibility_and_precision"
        elif multi_speaker and g.get("speaker"):
            role = "speaker_perspective"
            emotion = "authenticity"
        else:
            role = "development"
            emotion = "understanding"

        # Human editorial judgment: restraint first — do NOT add graphics on every beat
        keep_clean_footage = False
        if minimal_motion or (multi_speaker and role != "evidence_or_proof"):
            keep_clean_footage = True
        elif has_talking_head and role == "development" and idx % 2 == 1 and not numbers:
            keep_clean_footage = True

        if keep_clean_footage:
            primary_visual = "original_speaker_footage" if has_talking_head or multi_speaker else "clean_full_bleed_footage"
            supporting_visual = None
            text_treatment = "subtitles_only"
            camera = "hold_steady" if (minimal_motion or idx % 2 == 1) else "subtle_push_in_1.04"
            transition = "hard_cut"
            sound = "dialogue_only_clean_bed" if idx > 0 else "gentle_bed_entry"
            justification = "Hold real human footage and let the spoken message breathe without decorative clutter."
            restraint_applied = ["keep_original_footage", "no_additional_graphics", "let_moment_breathe"]
        elif numbers:
            primary_visual = "factual_numeric_evidence_card"
            supporting_visual = local_assets[idx % len(local_assets)] if local_assets else "verified_source_context"
            text_treatment = f"verified_figure_emphasis:{','.join(numbers[:3])}"
            camera = "deliberate_push_in_1.05"
            transition = "overlap_dissolve_8f" if idx > 0 else "clean_open"
            sound = "subtle_emphasis_tick"
            justification = f"Concrete numeric data ({', '.join(numbers[:3])}) benefits from clear visual anchoring."
            restraint_applied = ["verified_numbers_only", "one_dominant_focal_point"]
        elif role == "hook":
            primary_visual = local_assets[0] if local_assets else ("speaker_hook_framing" if has_talking_head else "editorial_title_hook")
            supporting_visual = "verified_context_visual" if not has_talking_head else None
            text_treatment = "kinetic_hook_headline" if not minimal_motion else "clean_lower_third"
            camera = "controlled_punch_in_1.06" if not minimal_motion else "hold_steady"
            transition = "clean_open"
            sound = "opening_accent_and_ducked_bed"
            justification = "Establish clear subject and thesis within the opening seconds with a single focal point."
            restraint_applied = ["single_focal_point", "zero_duplicate_headline"]
        elif role == "payoff_or_cta":
            primary_visual = "speaker_close_with_clean_cta" if has_talking_head else "editorial_closing_frame"
            supporting_visual = None
            text_treatment = "concise_closing_takeaway"
            camera = "gentle_settle_hold"
            transition = "hard_cut"
            sound = "natural_music_resolve_fade"
            justification = "Land the core takeaway cleanly and give the ending room to settle."
            restraint_applied = ["natural_ending_hold", "no_visual_clutter"]
        else:
            primary_visual = local_assets[idx % len(local_assets)] if local_assets else "contextual_visual_evidence"
            supporting_visual = None
            text_treatment = "minimal_keyword_anchor" if len(text) > 35 else "subtitles_only"
            camera = "ken_burns_subtle_pan" if not has_talking_head else "hold_steady"
            transition = "hard_cut" if idx % 2 == 0 else "overlap_wipe_8f"
            sound = "continuous_ducked_bed"
            justification = "Support spoken concept with relevant visual evidence while preserving pacing variety."
            restraint_applied = ["one_dominant_focal_point", "no_whoosh_spam"]

        # Natural Thai subtitle lines
        sub_lines = segment_thai_subtitle(text, max_chars=28)
        thai_check = validate_thai_text(text)

        beat_obj = {
            "beat_id": beat_id,
            "scene_id": f"scene_{idx + 1:02d}",
            "start": round(g["start"], 3),
            "end": round(g["end"], 3),
            "duration": dur,
            "speaker": g.get("speaker"),
            "spoken_content": text,
            "factual_numbers": numbers,
            "narrative_role": role,
            "intended_meaning": f"[{role}] {text[:80]}",
            "emotional_purpose": emotion,
            "primary_visual": primary_visual,
            "supporting_visual": supporting_visual,
            "subject_of_attention": numbers[0] if numbers else (g.get("speaker") or role),
            "text_treatment": text_treatment,
            "subtitle_lines": sub_lines,
            "thai_text_valid": thai_check["ok"],
            "camera_movement": camera,
            "transition": transition,
            "sound_design": sound,
            "editorial_justification": justification,
            "alternative_treatment": "Keep clean original footage with subtitles only if visual asset is weak.",
            "must_remain_unchanged": ["spoken_meaning", *([f"exact_number:{n}" for n in numbers])],
            "needs_media_research": (not keep_clean_footage) and (not local_assets) and primary_visual not in (
                "original_speaker_footage", "speaker_hook_framing", "speaker_close_with_clean_cta"
            ),
        }
        beats.append(beat_obj)

        storyboard.append({
            "scene_id": beat_obj["scene_id"],
            "beat_id": beat_id,
            "time_range": [beat_obj["start"], beat_obj["end"]],
            "focal_point": beat_obj["subject_of_attention"],
            "composition": "asymmetric_editorial" if idx % 3 == 1 else ("full_bleed_subject" if keep_clean_footage else "clean_focal_frame"),
            "primary_visual": primary_visual,
            "text_treatment": text_treatment,
            "camera": camera,
            "transition_in": transition,
        })

        decisions.append({
            "beat_id": beat_id,
            "editorial_checklist": {
                "improves_understanding": True,
                "supports_narrative": True,
                "strengthens_emotion": role in ("hook", "payoff_or_cta", "speaker_perspective"),
                "directs_attention": True,
                "provides_evidence": bool(numbers) or primary_visual == "contextual_visual_evidence",
                "visually_appropriate": True,
                "experienced_editor_would_keep": True,
            },
            "restraint_decisions": restraint_applied,
            "graphics_added": not keep_clean_footage,
            "reason": justification,
        })

    return beats, storyboard, decisions


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="AI Video Studio v2.0 Creative Director & Semantic Beat Planner")
    parser.add_argument("--project-dir", type=Path, required=True, help="Output project working directory")
    parser.add_argument("--transcript", type=Path, default=None, help="Whisper .transcript.json file")
    parser.add_argument("--srt", type=Path, default=None, help="SRT subtitle file")
    parser.add_argument("--script", default="", help="Raw script text if transcript/SRT not provided")
    parser.add_argument("--request", default="", help="User prompt/request for workflow routing")
    parser.add_argument("--category", default=None, help="Explicit content category override")
    parser.add_argument("--platform", default="tiktok_reels_shorts", help="Target platform")
    parser.add_argument("--aspect", choices=("9:16", "16:9", "1:1", "4:5"), default="9:16")
    parser.add_argument("--audience", default="general_thai_viewers")
    parser.add_argument("--brand", default=None)
    parser.add_argument("--quality-mode", choices=("FAST", "BALANCED", "PROFESSIONAL"), default="BALANCED")
    parser.add_argument("--has-talking-head", action="store_true")
    parser.add_argument("--minimal-motion", action="store_true")
    parser.add_argument("--multi-speaker", action="store_true")
    parser.add_argument("--local-asset", action="append", default=[], help="Supplied local media path(s)")
    parser.add_argument("--style-prefs", type=Path, default=None, help="Resolved style_memory JSON")
    parser.add_argument("--reference-profile", type=Path, default=None, help="reference_profile.json path")
    parser.add_argument("--resume", action="store_true", help="Resume from existing project_manifest.json if present")
    args = parser.parse_args()

    project_dir = args.project_dir.resolve()
    project_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = project_dir / "project_manifest.json"

    if args.resume and manifest_path.is_file():
        existing_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if existing_manifest.get("stages", {}).get("creative_direction") == "completed" and (project_dir / "beat_plan.json").is_file():
            existing_manifest["resumed_at"] = now_iso()
            manifest_path.write_text(json.dumps(existing_manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            print(json.dumps({"ok": True, "resumed": True, "manifest": str(manifest_path), "stages": existing_manifest["stages"]}, ensure_ascii=False, indent=2))
            return 0

    segments = load_segments(args.transcript, args.srt, args.script)
    full_text = " ".join(s.get("text", "") for s in segments).strip() or args.script or args.request
    route = detect_workflow_route(args.request or full_text)
    classification = classify_content(f"{args.request} {full_text}", args.category)
    cat = classification["primary"]
    direction = CATEGORY_DIRECTION.get(cat, DEFAULT_DIRECTION)
    factual_numbers = extract_factual_numbers(full_text)

    prefs = json.loads(args.style_prefs.read_text(encoding="utf-8")).get("preferences", {}) if args.style_prefs and args.style_prefs.is_file() else {}
    ref_prof = json.loads(args.reference_profile.read_text(encoding="utf-8")) if args.reference_profile and args.reference_profile.is_file() else None

    beats, storyboard, decisions = build_semantic_beats(
        segments,
        cat,
        has_talking_head=args.has_talking_head,
        minimal_motion=args.minimal_motion,
        multi_speaker=args.multi_speaker,
        local_assets=args.local_asset,
    )

    total_dur = round(beats[-1]["end"], 3) if beats else 0.0
    creative_brief = {
        "schema_version": "2.0",
        "generated_at": now_iso(),
        "quality_mode": args.quality_mode,
        "workflow_route": route,
        "content_classification": classification,
        "platform": args.platform,
        "aspect_ratio": args.aspect,
        "target_audience": args.audience,
        "brand": args.brand,
        "core_message": (beats[0]["spoken_content"] if beats else full_text)[:140],
        "creative_concept": f"{cat.replace('_', ' ').title()} — {direction['tone']}",
        "storytelling_approach": "Meaning-driven semantic beats with intentional restraint",
        "visual_direction": direction["visual_direction"],
        "typography_direction": prefs.get("subtitle_style", {"font": "LINE Seed Sans TH", "one_line": True}),
        "color_direction": prefs.get("colors", {"background": "#0B0E14", "accent": "#38BDF8"}),
        "camera_language": direction["camera_language"],
        "editing_rhythm": f"Semantic beat pacing ({len(beats)} beats across {total_dur}s; non-uniform durations)",
        "motion_language": direction["motion_language"],
        "sound_direction": direction["sound_direction"],
        "emotional_progression": [b["emotional_purpose"] for b in beats],
        "hook_strategy": beats[0]["editorial_justification"] if beats else "Direct subject clarity in first 2 seconds",
        "ending_strategy": beats[-1]["editorial_justification"] if beats else "Clean visual settle and natural music fade",
        "cta_strategy": "Concise single-action takeaway without repeating headline copy",
        "factual_numbers_locked": factual_numbers,
        "elements_to_avoid": sorted(set(direction["avoid"] + prefs.get("rejected_treatments", []))),
        "reference_applied": bool(ref_prof),
    }

    visual_direction = {
        "schema_version": "2.0",
        "aspect_ratio": args.aspect,
        "palette": creative_brief["color_direction"],
        "typography": creative_brief["typography_direction"],
        "safe_margins_pct": {"top": 14, "bottom": 18, "left": 6, "right": 14} if args.aspect == "9:16" else {"top": 8, "bottom": 10, "left": 6, "right": 6},
        "composition_variety": ["full_bleed_subject", "asymmetric_editorial", "clean_focal_frame"],
        "thai_typography_guardrails": {
            "padding_top_px": 24,
            "one_line_default": args.aspect == "9:16",
            "target_words_per_segment": [4, 5],
            "forbid_broken_combining_marks": True,
        },
        "anti_ai_slop_rules": creative_brief["elements_to_avoid"],
    }

    beat_plan = {
        "schema_version": "2.0",
        "duration_s": total_dur,
        "beat_count": len(beats),
        "non_uniform_pacing": len({round(b["duration"], 1) for b in beats}) > 1 if len(beats) > 1 else True,
        "beats": beats,
    }
    storyboard_doc = {"schema_version": "2.0", "aspect_ratio": args.aspect, "scenes": storyboard}
    edit_decisions_doc = {
        "schema_version": "2.0",
        "total_beats": len(decisions),
        "clean_restraint_beats": sum(1 for d in decisions if not d["graphics_added"]),
        "decisions": decisions,
    }

    (project_dir / "creative_brief.json").write_text(json.dumps(creative_brief, ensure_ascii=False, indent=2), encoding="utf-8")
    (project_dir / "beat_plan.json").write_text(json.dumps(beat_plan, ensure_ascii=False, indent=2), encoding="utf-8")
    (project_dir / "storyboard.json").write_text(json.dumps(storyboard_doc, ensure_ascii=False, indent=2), encoding="utf-8")
    (project_dir / "visual_direction.json").write_text(json.dumps(visual_direction, ensure_ascii=False, indent=2), encoding="utf-8")
    (project_dir / "edit_decisions.json").write_text(json.dumps(edit_decisions_doc, ensure_ascii=False, indent=2), encoding="utf-8")

    # Resumable versioned manifest
    input_hash = hashlib.sha256(full_text.encode("utf-8")).hexdigest()[:16]
    manifest = {
        "schema_version": "2.0",
        "studio_version": "2.0.0",
        "project_dir": str(project_dir),
        "input_fingerprint": input_hash,
        "quality_mode": args.quality_mode,
        "workflow_route": route["primary_route"],
        "created_at": now_iso(),
        "stages": {
            "creative_direction": "completed",
            "media_research": "pending" if any(b["needs_media_research"] for b in beats) else "skipped",
            "assembly": "pending",
            "sound_design": "pending",
            "qc_and_repair": "pending",
        },
        "artifacts": {
            "creative_brief": "creative_brief.json",
            "beat_plan": "beat_plan.json",
            "storyboard": "storyboard.json",
            "visual_direction": "visual_direction.json",
            "edit_decisions": "edit_decisions.json",
        },
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        json.dumps(
            {
                "ok": True,
                "resumed": False,
                "project_dir": str(project_dir),
                "category": cat,
                "route": route["primary_route"],
                "beat_count": len(beats),
                "clean_restraint_beats": edit_decisions_doc["clean_restraint_beats"],
                "factual_numbers": factual_numbers,
                "manifest": str(manifest_path),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
