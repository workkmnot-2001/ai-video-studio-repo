---
name: ai-video-studio
description: All-in-one local AI video editing & professional creative intelligence orchestrator (v3.1, zero API keys, no logins). Uses progressive disclosure & context-efficient routing across Creative Director semantic beat planning, Personal Style Memory, Deep Reference Analysis, Whisper CUDA transcription, Smart Media Research & local library, Remotion/HyperFrames/FFmpeg/CapCut motion graphics, Visual Compositing V3.1, Intelligent Sound Design (-14 LUFS), Anti-AI Slop 2.0 real-frame self-review, and 3-cycle targeted repair.
---

# AI Video Studio v3.1 — Context-Efficient Orchestrator

Single entry-point Global Skill (`/ai-video-studio`) for `9:16`, `16:9`, `4:5`, `1:1` videos — 100% local, zero API keys, zero logins, zero duplicate installs.

---

## Context & Token Efficiency Protocol (Mandatory — Zero Detail Loss)
1. **Progressive Loading**: Read **only** the `references/*.md` file(s) and child skill(s) mapped to the detected route below. Never preload unrelated skills/references.
2. **Tiered QC Image Inspection**: Scan 2 fps contact sheets with `read_file(..., ImageOptions={MediaResolution: "low"})` or `"medium"` first; escalate to `"high"` **only** on suspect/boundary frames (Thai tone marks, halos, seams, flicker).
3. **Disk-to-Disk JSON & Log Redirection**: Never dump full `*.transcript.json`, `storyboard.json`, `beat_plan.json`, `qc_report.json`, or verbose FFmpeg/Whisper/Remotion stdout into chat. Pass file paths directly between CLIs, redirect verbose stdout to `<project_dir>\work\logs\<step>.log` (return exit code + concise summary; open log only on error), and read `review_summary.md` or query targeted beats.
4. **Subagent Context Isolation**: Delegate heavy exploratory/iterative phases (`media_research`, `reference_analysis`, 3-cycle `self-review` repair) to a subagent; return only concise summary + verified paths.
5. **Batching & Checkpoints**: Batch sequential CLI steps in one shell call. Between phases (Planning → Assembly → QC), resume via `project_manifest.json` (`--resume`) + `<project_dir>\handoffs\<slug>.md` (recommend `/compact` on long sessions).

---

## Automatic Workflow Routing & On-Demand References

Detect intent and run **only** required stages. References live in `%USERPROFILE%\.gemini\config\skills\ai-video-studio\references\`:
- `craft_and_compositing.md` — Anti-AI Slop 2.0, Visual Compositing V3.1 (7 checks), Grapheme-Aware Thai V3.1, Motion Behaviors (`M01`–`M23`)
- `style_memory_and_archetypes.md` — 6-level Style Memory priority + 4 Saved Reference Archetypes
- `production_pipeline.md` — Project Folder-First layout, Storage Hygiene, 8-step CLI pipeline, V2 Targeted Repair

| Route | Load Reference(s) | Child Skill(s) / CLIs |
|---|---|---|
| `full_production` / `long_to_short` | `production_pipeline.md`, `craft_and_compositing.md`, `style_memory_and_archetypes.md` | Only stages needed |
| `targeted_repair` (V2) | `production_pipeline.md` (V2) + `craft_and_compositing.md` *(if visual/Thai)* | `self-review`, `media-research --changed-beats` |
| `reference_analysis` | `style_memory_and_archetypes.md` | `watch`, `reference-analyze` |
| `capcut_upgrade` | `production_pipeline.md` (Hygiene + Step 6) | `hybrid-creator-capcut`, `export_draft.py` |
| `motion_graphics` | `craft_and_compositing.md` | `motion-graphics-router`, `visual-compositor` |
| `subtitle_only` | `craft_and_compositing.md` *(Thai)*, `production_pipeline.md` *(Folder + Step 3)* | `ffmpeg-audio-cut`, `whisper-local` |
| `media_research` | `production_pipeline.md` *(Step 5)* | `media-research`, `media-library` |
| `audio_mastering` | `production_pipeline.md` *(Step 7)* | `ffmpeg-audio-cut`, `sound-director`, `master-audio`, `earshot` |
| `quality_review` | `craft_and_compositing.md`, `production_pipeline.md` *(Step 8)* | `self-review`, `qc-frames`, `visual-compositor` |

**Quality Modes**: `FAST` (light plan, low-res preview, core QC) · `BALANCED` *(default: full brief, media eval, Anti-AI Slop & real-frame QC)* · `PROFESSIONAL` (deep ref, full choreography, expanded temporal QC, <=3 repair cycles). Never silently degrade final delivery quality.

---

## Child Skills, Shared Runtimes & CLI Tools (Reuse Only)
- **Skills (`%USERPROFILE%\.gemini\config\skills\`)**: `watch\SKILL.md`, `ffmpeg-audio-cut\SKILL.md`, `hybrid-creator-capcut\SKILL.md`, `media-research\SKILL.md`, `motion-graphics-router\SKILL.md`
- **CLIs (`video-studio\bin\`)**: `reference-analyze`, `creative-director`, `style-memory`, `whisper-local`, `media-research`, `media-library`, `visual-compositor`, `sound-director`, `master-audio`, `earshot`, `qc-frames`, `self-review`
- **Venv / Motion / Local Stores (`%USERPROFILE%\.gemini\antigravity\scratch\video-studio\`)**: `.venv\Scripts\python.exe` (CUDA auto + CPU fallback), `templates\motion\motionPrimitives.ts`, `scripts\visual_compositor.py`, private `memory\` & `media_library\` (outside tracked repo)

---

## Always-On Guardrails
- **Project Folder-First**: Isolate new jobs in `<target_root>\<project_slug>\` (`source\`, `work\`, `out\`, `handoffs\`); never overwrite original media or live CapCut drafts.
- **User Intent First**: Explicit user instructions always override `style-memory`; never auto-promote one-time revisions.
- **Zero Fabrication**: Never fabricate footage, stats, quotes, logos, or subjective QC scores; always verify real frames before delivery.
- **Thai Grapheme Safety**: `paddingTop >= 24px`, whole-word `Intl.Segmenter("th")` animation only; never slice Thai vowels/tone marks.
