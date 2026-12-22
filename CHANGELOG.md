# Changelog

All notable changes to **AI Video Studio** (by `workkmnot-2001`) are documented in this file.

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
