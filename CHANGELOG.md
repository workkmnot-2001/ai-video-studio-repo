# Changelog

All notable changes to **AI Video Studio** (by `workkmnot-2001`) are documented in this file.

## [3.1.0] - 2026-12-24

### Changed — Unified v3.1 Versioning Series
- Unified repository, Global Skills (`ai-video-studio`, `motion-graphics-router`), installer, doctor, and documentation to **`v3.1.0`** to align with Visual Compositing V3.1, Grapheme-Aware Thai V3.1, and Motion Collection 1 (v3.1).
- Adopted `v3.x.x` incremental versioning for subsequent minor/patch updates until the next major full release.

## [2.1.0] - 2026-12-24

### Added — Context & Token Efficiency Architecture + Visual Compositing V3.1
- **Progressive Disclosure Skill Architecture (`skills/ai-video-studio/`):**
  - Refactored `SKILL.md` into a lean (~5.5 KB vs 15.7 KB, ~65% smaller initial load) orchestrator & route table while preserving **100% of craft, technical, and QC details** in 3 on-demand modules:
    - `skills/ai-video-studio/references/craft_and_compositing.md` (Anti-AI Slop 2.0, Visual Compositing V3.1 7-question checklist, Grapheme-Aware Thai rules, Collection 1 8/8 Approved Motion Behaviors `M01`–`M23`).
    - `skills/ai-video-studio/references/style_memory_and_archetypes.md` (strict 6-level Style Memory priority + 4 Saved Personal Reference Archetypes).
    - `skills/ai-video-studio/references/production_pipeline.md` (Project Folder-First layout with `work\logs\`, Storage Hygiene & Anti-Bloat rules, 8-step CLI pipeline, V2 Targeted Repair).
- **Context & Token Efficiency Protocol (Zero Detail Loss):**
  - On-demand reference & child-skill routing per detected intent (`subtitle_only`, `audio_mastering`, `targeted_repair`, etc.).
  - Tiered QC image inspection (`MediaResolution: "low"/"medium"` for 2 fps contact sheet overview → `"high"` only on flagged/boundary frames).
  - Disk-to-disk JSON handoff & `work\logs\*.log` stdout redirection to keep raw JSON/FFmpeg/Whisper/Remotion logs out of chat context.
  - Subagent context isolation guidance for heavy exploratory/iterative phases (`media_research`, `reference_analysis`, 3-cycle `self-review`) + command batching & `/compact` phase checkpoints.
- **Visual Compositing Intelligence V3.1 & Grapheme-Aware Thai (`scripts/visual_compositor.py`, CLI: `visual-compositor`):**
  - Added `visual_compositor.py` (horizon/ground-plane/lighting/color-temp analysis, cutout halo/elevation audit, `photorealistic` vs `graphic_collage` / `intentional_surreal` compatibility validation, rendered seam & floating-object checks).
  - Extended `scripts/self_review.py` with `COMPOSITING_VALIDATION_CHECKS` (V3.1 Anti-AI Slop visual compositing & Thai grapheme rejection markers).
  - Synced `skills/motion-graphics-router/SKILL.md` with V3.1 rigs (`Camera3D_V3.tsx`, `GroundedSurfaceRig.tsx`, `GraphemeAwareThai.tsx`, `moderngl` PBR `M23`, Collection 1 8/8 Approved Motion Behaviors, Zero-Seam Physical Mask Transitions).

### Changed
- **Lifecycle Scripts (`install.ps1`, `release.ps1`, `doctor.ps1`):**
  - Upgraded `install.ps1` & `release.ps1` to recursively install, sync, expand, and sanitize `%USERPROFILE%` across both `SKILL.md` and `references/*.md` skill modules.
  - Added `visual-compositor.cmd` CLI shim in `install.ps1` and progressive reference + `visual_compositor.py` checks in `doctor.ps1`.
- Updated `README.md`, `docs/GUIDE_TH.md`, and `docs/WORKFLOW_ARCHITECTURE.md` to `v2.1.0`.

## [2.0.0] - 2026-12-22

### Added — Professional Creative Intelligence (All 8 Upgrade Areas)
- **P0 — Creative Director & Semantic Beat Planner (`scripts/creative_director.py`, CLI: `creative-director`):**
  - Automatic content classification across 18+ genres, automatic workflow routing (skips expensive stages for simple edits), and 3 quality modes (`FAST` / `BALANCED` / `PROFESSIONAL`).
  - Generates `creative_brief.json`, non-uniform semantic `beat_plan.json`, `storyboard.json`, `visual_direction.json`, `edit_decisions.json` (7-question human editorial restraint audit), and resumable `project_manifest.json` (`--resume`).
  - Built-in Thai subtitle natural phrase segmentation, combining-mark validator, and factual number locking.
- **P0 — Anti-AI Slop 2.0, Self-Review & Targeted Repair (`scripts/self_review.py`, CLI: `self-review`):**
  - Real-frame & temporal inspection on rendered videos (first/last frames, 2 fps contact sheets, black/frozen/flicker/static-outer-box detection, loudness/clipping/silence, Thai combining marks & overflow, factual number verification, and timeline repetition/slop audit).
  - Configurable 100-point rubric (`quality_score.json`) separating objective scores from unassessed subjective review (never fabricating scores) + critical-error delivery blockers.
  - Up to 3 automated targeted repair cycles (`repair_log.json`, `review_summary.md`), preserving original files.
- **P0 — Smart Media Research & Local Library (`scripts/media_library.py`, CLI: `media-library`):**
  - Real candidate evaluator (resolution, 2D Laplacian sharpness, aspect/crop fit, watermark heuristics, color distance, perceptual dHash dedup, lexical relevance, and strict rejection of metaphorical footage for documentary/factual evidence).
  - Private persistent local media library outside tracked repo (`media_library/library_index.json`) with deduplication, stale pruning, and quota bounds.
- **P1 — Deep Reference Analyzer (`scripts/reference_analyzer.py`, CLI: `reference-analyze`):**
  - Analyzes real reference video frames + audio (palette, exposure, contrast, saturation, color temp, negative space, FFmpeg scene cuts & shot durations, inter-frame motion energy, librosa BPM) and merges multi-reference profiles by role (`typography`, `motion`, `color`, `sound`, `rhythm`).
- **P1 — Professional Motion Graphics Primitives (`templates/motion/motionPrimitives.ts`):**
  - Reusable Remotion/TypeScript primitives: curated cubic-bezier & overshoot easings, deterministic 2.5D camera rig, Thai-safe kinetic mask reveals (`paddingTop >= 24px`), staggered reveals, and zero-dead-air clip-path wipes.
- **P1 — Personal Style Memory (`scripts/style_memory.py`, CLI: `style-memory`):**
  - Private machine-local preference store outside tracked repo (`memory/style_memory.json`) with strict 6-level priority resolution, isolated brand/client/project/platform/temporary scopes, and full inspect/set/resolve/forget/reset/toggle/export/import commands.
- **P1 — Intelligent Sound Design (`scripts/sound_director.py`, CLI: `sound-director` + `master_audio.py` upgrades):**
  - Analyzes voiceover pauses, emphasis peaks, noise floor, dynamic range, and BGM masking risk to generate anti-whoosh-spam `sound_plan.json`.
  - Extended `master_audio.py` with optional `--denoise` (`afftdn`) and `--stems-dir` (separate VO & ducked BGM stems for CapCut/NLE).
- **Schemas, Tests & Thai Documentation:** Added `schemas/v2_schemas.json`, `refs/editorial_and_slop_v2.md`, `docs/QUALITY_CONTROL_TH.md`, and 20-scenario functional regression suite `tests/run_v2_tests.py`.

### Changed
- Upgraded all 5 existing Global Skills in-place (`ai-video-studio`, `hybrid-creator-capcut`, `media-research`, `ffmpeg-audio-cut`, `motion-graphics-router`) using progressive disclosure while keeping `/ai-video-studio` as the single entry point and preserving 100% backward compatibility.
- Upgraded `install.ps1` (deploys schemas, motion primitives, and all 11 `.cmd` shims while preserving `memory/` and `media_library/`) and `doctor.ps1` (reports required/optional tools, rendering engines, GPU/CPU fallbacks, and local private stores).
- Updated `docs/COMPATIBILITY_MATRIX.md` with full Section 12 open-source tool evaluation, `docs/WORKFLOW_ARCHITECTURE.md`, `docs/GUIDE_TH.md`, and `README.md`.

## [1.2.0] - 2026-12-22

### Added
- **New Global Skill — `hybrid-creator-capcut`:** Folder-agnostic vertical `9:16` (`1080×1920`, `60 fps`) CapCut-First editing workflow with separated transparent ProRes 4444 `.mov` video overlays (`elements_video_kit/`), zero auto camera keyframes, locked empty `Track 0` (`attribute = 4`), mobile-bold scale, fixed 1-line Thai subtitle styling (`transform_y = -0.64`), and native CapCut effects boundary.
- **Anti-Static-Box & QC FAIL Gate (`skills/ai-video-studio/SKILL.md`):**
  - Added **No Static Single-Frame Box Trap** (multi-angle cinematography over frozen outer frames).
  - Added **No Fake Flat-CSS Photorealistic 3D/Hardware**.
  - Added **No Hard-Cut Slide-Flipping & Zero Duplicate Copy**.
  - Added **Static-Box / Cramped-Content FAIL Gate** for 2 fps contact sheet audits.
- **CapCut Desktop 10.x Technical Guardrails (`skills/ffmpeg-audio-cut/SKILL.md`):** Documented close-before-write safety, safe non-destructive patching with dynamic track detection, `render_index_track_mode_on` ascending layer order, independent Thai subtitle font metadata, `pyCapCut` `KFTypeScaleX -> KFTypeScaleY` keyframe clone fix, and `_fastseek.mp4` (`-g 15 -bf 0 -tune fastdecode`).

### Changed
- Added `hybrid-creator-capcut` to `doctor.ps1`, `release.ps1`, and `ai-video-studio` Child Skills.

## [1.1.0] - 2026-12-22

### Added
- **Semantic Versioning & Governance:** Added `VERSION`, `CHANGELOG.md`, Git release tags (`v1.0.0`, `v1.1.0`), and `.github/CODEOWNERS` (`@workkmnot-2001`).
- **Lifecycle PowerShell Scripts:**
  - `doctor.ps1` — One-command read-only health check for version, Global Skills, `.venv` packages, CUDA DLLs, host Chrome/Edge, FFmpeg/FFprobe, and `yt-dlp`.
  - `update.ps1` — One-command user updater (`git pull --ff-only` + smart package check + version summary).
  - `release.ps1` — Owner-only maintainer publisher that syncs live skills/scripts, sanitizes user paths, runs privacy/syntax checks, tags, and pushes safely.
- **Reusable Studio CLI Tools:**
  - `scripts/master_audio.py` (`master-audio`) — Reusable 100% local voice cleanup, sidechain-ducked BGM, millisecond SFX placement, and two-pass FFmpeg `loudnorm` mastering to `-14.0 LUFS` / `-1.5 dBTP`.
  - `scripts/qc_frames.py` (`qc-frames`) — Automated Real-Frame QC generating 2 fps 5×2 contact sheets, exact timestamp PNG frames, `ffprobe` stream audit, and audio `volumedetect` JSON report.
- **Installer Options:** Added `-WithCapCut` and `-WithWatch` flags plus `.installed_version` stamping and `master-audio.cmd` / `qc-frames.cmd` shims in `install.ps1`.
- **README Polish:** Added **Design First & Anti-AI Slop** badge and highlight callout on the main page.

### Changed
- **License:** Switched from MIT to **All Rights Reserved — Personal & Authorized Use Only** (`© 2026 workkmnot-2001`; redistribution and unauthorized sharing prohibited).
- **Whisper Portability (`scripts/whisper_cut.py`):** Changed default `--device` from `cuda` to `auto` with clean `cublas64_12.dll` / `cudnn_ops64_9.dll` probing so CPU-only laptops run cleanly without warnings while NVIDIA RTX GPUs still auto-accelerate.
- **Skill Portability (`ffmpeg-audio-cut`, `motion-graphics-router`, `ai-video-studio`):** Generalized GPU notes (CUDA auto-detect + CPU fallback), updated PowerShell guidance, expanded verified Thai fonts, and wired `master-audio`, `qc-frames`, and `doctor.ps1`.

## [1.0.0] - 2026-12-22

### Added
- Initial portable release of Global Skills (`ai-video-studio`, `media-research`, `ffmpeg-audio-cut`, `motion-graphics-router`), 5 local Python scripts, `install.ps1`, Thai & English documentation (`docs/`), and ready-to-use prompt templates (`refs/`).
