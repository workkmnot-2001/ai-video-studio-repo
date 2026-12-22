---
name: hybrid-creator-capcut
description: >-
  Folder-agnostic Hybrid Creator vertical 9:16 editing workflow for CapCut Desktop handoff
  with separated animated transparent Video Overlays (.mov ProRes 4444, 60 fps). Use by default
  when preparing talking-head Reels/Shorts/TikTok CapCut drafts with modular motion graphics
  in any workspace, unless the user requests a different creative style or standalone MP4 only.
---

# Hybrid Creator — CapCut-First & Modular Video Overlay Workflow (v2.0)

Reusable vertical `9:16` (`1080×1920`, `60 fps`) editing standard designed for fast, clean handoff into **CapCut Desktop** from any project directory, integrated with v2.0 Creative Director restraint, Personal Style Memory, and separate audio stems.

## 1. Deliverable & Handoff Policy
- **CapCut-First Default**: Produce an editable **CapCut Desktop Draft** (separate new draft name, e.g., `AI_<name>_V2`, never overwriting originals) paired with **individual animated transparent Video Overlays (`.mov` ProRes 4444, 60 fps)** in `<project_dir>/elements_video_kit/`. Render a full standalone Master MP4 only when explicitly requested (or in Dual-Output mode).
- **Respect Style Memory & Active Brief**: Resolve brand/client preferences via `style-memory resolve`; explicit current user instructions always take top priority.
- **CapCut Safety & User-Edit Preservation**:
  - Always ask the user to confirm `CapCut.exe` is closed before creating, patching, or registering any draft.
  - Keep **Track 0 (Main Track) empty and locked (`attribute = 4`)** so clips on free tracks never magnetically ripple-shift; never insert clips into any track the user locked.
  - When updating a draft the user already edited, back up `draft_content.json`, detect tracks dynamically by asset path, and preserve all user tracks (`filter`, `adjust`, `effect`, `Compound clips`, custom keyframes).

## 2. Timeline, Framing & Zero Auto Keyframes
- **Source Prep**: If source GOP causes scrub lag, re-encode once with `-g 15 -bf 0 -tune fastdecode` (`_fastseek.mp4`). Apply `1.08x` speed once (never double-speed) unless a different speed is requested.
- **Layer Order**: Enable `"render_index_track_mode_on": true` and order video tracks bottom-to-top (`speaker` → `screen/chart` → `broll` → `backdrop/scrim` → `overlay layers 1..3`) with ascending `render_index`.
- **Speaker Track**: Fullscreen `9:16` talking-head framing with head positioned comfortably below the top ~15% guide line (typical anchor `scale ≈ 1.34`, `transform_y ≈ -0.11`, adapted to the clip's source crop).
- **Zero Auto Camera Keyframes**: Leave `common_keyframes = []` on all tracks by default (no auto zoom-in, zoom-out, or pan) so the user can craft their own Punch Zoom-Out hook, Step-Zoom, and pans cleanly inside CapCut (unless the user explicitly requests keyframed camera motion).
- **Real Screen / Chart Track**: Show real screen/slide footage only during beats where the speaker explicitly refers to it (`muted`), paired with a separate dark top-frame cutout mask overlay so background studio monitors never bleed behind the slide.

## 3. Separated Animated Video Overlays (`elements_video_kit/`)
- **One Element = One Transparent `.mov`**: Render every animated badge, card, counter, chart sheet, highlight wipe, or reticle as its own separate `1080×1920`, `60 fps` transparent ProRes 4444 `.mov` (`--image-format=png --pixel-format=yuva444p10le`) using `templates/motion/motionPrimitives.ts` — never fuse unrelated objects onto one flat plate and never bake editable overlays when separate tracks were requested.
- **Mobile-Bold Scale**: Design cards, plaques, and badges **~30–40% larger** directly in Remotion (matching ~140%–160% phone-legible scale in CapCut).
- **Reusable Static Assets (`elements_kit/`)**: Include separate `dim_backdrop.png`, `bottom_scrim_feather.png` (soft-feathered Split-Mask scrim for caption legibility), and tight-cropped real photographic cutouts when relevant. Register every asset in the CapCut Media Bin.

## 4. Thai Subtitles (`subtitles_th`)
- **Independent 1-Line Clips**: Keep captions 1-line per clip (~4–5 words on natural Thai phrase boundaries, `type = "text"`, `config.subtitle_sync = false`, `auto_wrapping = false`, zero orphaned Thai combining marks).
- **Typography & Fixed Safe Position**: `LINE Seed Sans TH App`, size `18`, white text + dark translucent rounded pill (`#0A0C10`, `alpha = 0.72`, `round_radius = 0.28`), locked at **`transform_y = -0.64`** throughout the entire clip (never jumping vertically between beats).
- **Entry Animation**: Attach locally cached CapCut **`Pop In`** (`0.17s`, `duration = 166666`, `resource_id = 7648937452383587604`) when cache exists.

## 5. Audio Stems & Native CapCut Effects Boundary
- Generate separate editable stems with `master-audio --stems-dir` (`vo_clean_stem.wav`, `bgm_ducked_stem.wav`) plus targeted `sfx_earshot` cues from `sound-director` (never doubled, no whoosh-on-every-cut).
- **Do not inject fragile CapCut Pro/online effects via JSON** (`4K`, `Adjust`, `Fuller Voice`, `Play Pendulum`, `Glow 2`) — leave color grading, voice filters, and pendulum/glow polish for the user to apply natively inside CapCut.

## 6. Verification Before Handoff
1. Render a contact-sheet overview of all `.mov` overlays (`_video_kit_overview.jpg`) and inspect visually via `read_file`.
2. Run `self-review` on any rendered preview MP4 and verify all facts, currencies, and cited news statistics match the spoken words and original source scope (zero fabricated stats or premature reveals).
3. Confirm `CapCut.exe` is closed before writing/registering the draft, then verify `Track 0` empty & locked (`attr = 4`), ascending `render_index`, `0` keyframes (when enabled), `100%` Media Bin `exists = True`, and original drafts untouched.
