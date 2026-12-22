---
name: ai-video-studio
description: All-in-one local AI video editing & professional creative intelligence orchestrator (v2.0, zero API keys, no logins). Automatically routes workflows across Creative Director semantic beat planning, Personal Style Memory, Deep Reference Analysis, Whisper CUDA transcription, Smart Media Research & local library, Remotion/HyperFrames/FFmpeg/CapCut motion graphics, Intelligent Sound Design (-14 LUFS), Anti-AI Slop 2.0 real-frame self-review, and 3-cycle targeted repair.
---

# AI Video Studio v2.0 — Professional Creative Intelligence Orchestrator

Single entry-point Global Skill (`/ai-video-studio`) for creating, editing, reviewing, and upgrading videos (`9:16`, `16:9`, `4:5`, `1:1`) 100% locally with zero mandatory API keys, zero logins, and zero duplicate installs.

## Child Skills, Shared Runtimes & CLI Tools (Reuse Only)
- **Analyze Reference**: `watch` (`%USERPROFILE%\.gemini\config\skills\watch\SKILL.md`) + `reference-analyze` (`reference_analyzer.py`)
- **Creative Direction & Style Memory**: `creative-director` (`creative_director.py`), `style-memory` (`style_memory.py`)
- **Audio, Whisper CUDA & Intelligent Sound**: `ffmpeg-audio-cut` (`%USERPROFILE%\.gemini\config\skills\ffmpeg-audio-cut\SKILL.md`) + `whisper-local`, `sound-director`, `master-audio`, `earshot`
- **Hybrid Creator CapCut Handoff**: `hybrid-creator-capcut` (`%USERPROFILE%\.gemini\config\skills\hybrid-creator-capcut\SKILL.md`)
- **Smart Media Research & Library**: `media-research` (`%USERPROFILE%\.gemini\config\skills\media-research\SKILL.md`) + `media-research`, `media-library`
- **Motion Graphics Engines**: `motion-graphics-router` (`%USERPROFILE%\.gemini\config\skills\motion-graphics-router\SKILL.md`) + `templates/motion/motionPrimitives.ts`
- **Self-Review & Targeted Repair**: `qc-frames` (`qc_frames.py`), `self-review` (`self_review.py`)
- **Shared Python Venv**: `%USERPROFILE%\.gemini\antigravity\scratch\video-studio\.venv\Scripts\python.exe` (CUDA auto-detect + CPU fallback)
- **Private Local Data (Outside Tracked Repo)**: `%USERPROFILE%\.gemini\antigravity\scratch\video-studio\memory\` & `media_library\`

---

## Automatic Workflow Routing & Quality Modes

Detect intent from the user's request and invoke **only** the required stages (never run a full production pipeline for a simple subtitle fix or audio master):
- Supported routes: `full_production`, `targeted_repair` (V2 revision), `reference_analysis`, `capcut_upgrade`, `motion_graphics`, `subtitle_only`, `media_research`, `audio_mastering`, `quality_review`, `long_to_short`.
- **Quality Modes**:
  - `FAST`: Lightweight planning, low-res preview, core technical QC.
  - `BALANCED` *(default)*: Full Creative Director brief, contextual media evaluation, standard Anti-AI Slop & real-frame QC.
  - `PROFESSIONAL`: Deep reference analysis, full storyboard + motion choreography, expanded temporal QC, and up to 3 targeted repair cycles.
  - Never silently degrade final delivery quality because a preview mode was used.

---

## Core Craft Principles (Meaning Before Motion, Anti-AI Slop 2.0)
- **Design first, code second**: Understand core message, audience, platform, speaker energy, and factual numbers before creating graphics.
- **Human Editorial Restraint**: Before adding any graphic, effect, or cutaway, ask if it improves understanding, supports narrative, strengthens emotion, directs attention, or provides real evidence. Keeping original speaker footage, clean hard cuts, holds, and silence is often stronger than adding graphics.
- **Anti-AI Slop 2.0 Guardrails**:
  - Avoid unjustified floating rounded cards, fake dashboards/terminals, decorative clicks, generic glassmorphism, cheap neon glow, random particles/HUDs, overused arrows, constant camera zoom/shake, whoosh-on-every-cut, identical scene durations, repeated layouts/transitions, and full-screen text on every sentence (allow only when explicitly justified by brief/brand/reference).
  - **No Static Single-Frame Box Trap**: Never lock the whole video inside one frozen outer frame/skin (>50% of screen) swapping only an inner box. Use multi-angle cinematography (Macro → Full-screen Zoom-Through → Angle Cut → Pull-back).
  - **No Fake Flat-CSS Photorealistic 3D/Hardware**: Use real assets, clean editorial vector craft, or actual 3D renders instead of flat CSS box-shadow skins.
  - **No Hard-Cut Slide-Flipping & Zero Duplicate Copy**: Use purposeful motion/overlaps for screen changes and never repeat identical headline/CTA copy in two zones of the same frame.
  - **Factual Integrity**: Never fabricate real-world footage, statistics, news, quotes, logos, or financial figures; never use metaphorical footage as documentary evidence.
- **Thai Language Optimization**: Protect Thai vowels/tone marks (`paddingTop >= 24px`, zero orphaned combining marks, no unsupported glyphs like `→`/`⚠` in `LINE Seed Sans TH App`), natural 1-line ~4–5 word phrase breaks on `9:16`, locked safe position, no face obstruction.

---

## Personal Style Memory Priority Order (Strict)
Resolve local preferences via `style-memory resolve` before planning:
1. Current explicit user instructions *(ALWAYS wins)*
2. Current project-specific / temporary requirements
3. Current approved brand or client profile *(strictly isolated per brand)*
4. Current approved reference profile
5. Approved global / platform preferences
6. System defaults

Never let stored memory override current instructions; never auto-promote a one-time revision into a global rule without user approval.

---

## Default Production Pipeline (Resumable via `project_manifest.json`)

1. **Inspect Project & Load Style Memory**: Check local assets, protect all original media & CapCut drafts, resolve preferences (`style-memory resolve`).
2. **Deep Reference Analysis** *(when reference(s) provided)*:
   ```powershell
   reference-analyze analyze "<ref.mp4>" --role general --out "<project_dir>\reference_profile.json"
   ```
   Supports multi-reference role merging (`typography`, `motion`, `color`, `sound`, `rhythm`) without cloning protected scenes.
3. **Speech Transcription & Alignment** *(when speech audio exists)*:
   ```powershell
   whisper-local "<voiceover_or_video>" --language th --out-dir "<project_dir>"
   ```
4. **Creative Director & Semantic Beat Planning** *(mandatory before assembly)*:
   ```powershell
   creative-director --project-dir "<project_dir>" --transcript "<name>.transcript.json" --aspect 9:16 --quality-mode BALANCED
   ```
   Produces `creative_brief.json`, non-uniform semantic `beat_plan.json`, `storyboard.json`, `visual_direction.json`, `edit_decisions.json`, and resumable `project_manifest.json` (pass `--resume` after interruption).
5. **Smart Media Research & Local Library** *(auto-triggered only for uncovered beats)*:
   - Search local project assets and `media-library index-search` first.
   - Run `media-research plan-build --request beat_request.json --project-dir "<project_dir>"` (use `--skip-research` for 0 external calls; `--changed-beats` for revisions).
   - Evaluate candidates with `media-library evaluate` (resolution, sharpness, crop fit, watermark check, semantic/evidence match, dHash dedup) and index approved files with `media-library index-add`.
6. **Scene Assembly & Motion Graphics**:
   - Route via `motion-graphics-router` (Remotion with `templates/motion/motionPrimitives.ts`, HyperFrames, FFmpeg, Manim, or CapCut via `hybrid-creator-capcut` / `export_draft.py`).
   - Preserve Dual-Output Safe Mode (never overwrite pre-existing CapCut drafts; confirm `CapCut.exe` closed before draft writes).
7. **Intelligent Sound Design & Mastering**:
   ```powershell
   sound-director --vo "<voiceover>" --bgm "<bgm>" --beat-plan "<project_dir>\beat_plan.json" --out "<project_dir>\sound_plan.json"
   master-audio --vo "<voiceover>" --bgm "<bgm>" --out "<project_dir>\master_mix.wav" --stems-dir "<project_dir>\stems"
   ```
   Dialogue-first `-14.0 LUFS` / `-1.5 dBTP`, sidechain ducking, anti-whoosh-spam, natural music fades, optional `--denoise` and stems.
8. **Real-Frame Self-Review & Targeted Repair Loop (Mandatory Before Delivery)**:
   ```powershell
   self-review "<rendered.mp4>" --out-dir "<project_dir>\qc" --srt "<sub.srt>" --beat-plan "<project_dir>\beat_plan.json" --storyboard "<project_dir>\storyboard.json" --creative-brief "<project_dir>\creative_brief.json" --repair --max-cycles 3
   ```
   - Inspects first/last frames, 2 fps contact sheets, black/frozen/flicker/static-box frames, loudness/clipping, Thai subtitle integrity, factual numbers, and timeline repetition.
   - Outputs `qc_report.json`, `quality_score.json` (separating objective scores from unassessed subjective review — never fabricating scores), `repair_log.json`, and `review_summary.md`.
   - Visually inspect contact sheets & boundary frames with `read_file`. Critical errors block delivery regardless of score. If unresolved after 3 cycles, preserve the best verified preview and report remaining issues honestly.

---

## V2 Revision / Targeted Repair Mode
When given timestamped feedback or `--changed-beats`:
1. Audit current output via `self-review` + user notes.
2. Repair only affected beats, preserving locked shots, user CapCut edits, and cached assets (`--changed-beats`).
3. Re-render, re-validate real frames, report verified fixes and remaining limitations, and record only explicitly approved preferences into `style-memory`.
