# AI Video Studio (`ai-video-studio`)

An **all-in-one, 100% local, zero-API-key** Antigravity Global Skill pack & Python toolkit for AI-assisted video editing, Thai/English word-level transcription, public media research, motion graphics orchestration, camera motion choreography, CapCut/NLE hybrid export, and `-14 LUFS` audio mastering.

> **100% Free & Local:** No paid APIs, no logins, no cookies, no credentials stored. Uses local `FFmpeg`, `faster-whisper` (NVIDIA CUDA or CPU), `ddgs`, host Chrome via `Playwright`, `yt-dlp`, `Remotion` / `HyperFrames`, and `earshot`.

---

## Included Skills & Scripts

| Component | Path | Purpose |
| --- | --- | --- |
| **`/ai-video-studio`** | `skills/ai-video-studio/SKILL.md` | Unified master orchestrator (Anti-AI Slop principles, V1 pipeline, Camera Motion, Dual-Output CapCut + MP4, Real-Frame QC, V2 Revision mode) |
| **`media-research`** | `skills/media-research/SKILL.md` + `scripts/media_research.py` | Zero-API-key Web/News/Image/Video search (`ddgs`), static HTML image discovery, isolated anonymous JS article screenshots (host Chrome), bounded public video trimming (`yt-dlp` + `FFmpeg`), `credits.json` & `media_plan.json` |
| **`ffmpeg-audio-cut`** | `skills/ffmpeg-audio-cut/SKILL.md` + `scripts/whisper_cut.py`, `silence_cut.py`, `beat_sync.py`, `export_draft.py` | Silence cutting, Thai/English word-level Whisper CUDA transcription, beat sync, and hybrid export (MP4 `h264_nvenc`, non-destructive CapCut Draft, FCPXML/OTIO/EDL) |
| **`motion-graphics-router`** | `skills/motion-graphics-router/SKILL.md` | Engine selection & commands for Remotion, HyperFrames, Motion Canvas, Revideo, Manim, and FFmpeg |

---

## Quick Install (Windows PowerShell)

### 1. Prerequisites
Ensure you have Python 3.11+, Node.js 22+, Git, FFmpeg/FFprobe, and `yt-dlp` on `PATH` (e.g., via `winget`):
```powershell
winget install Gyan.FFmpeg yt-dlp.yt-dlp
```
*(If PowerShell blocks `npm.ps1` / `npx.ps1`, run once: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.)*

### 2. Install Global Skills, Scripts & CLI Shims
```powershell
git clone https://github.com/workkmnot-2001/ai-video-studio-repo.git
cd ai-video-studio-repo

# Standard install (CPU Whisper + all tools):
.\install.ps1

# Or with NVIDIA RTX CUDA acceleration for faster-whisper:
.\install.ps1 -WithCuda
```

Open a **new terminal** and invoke `/ai-video-studio` in **any project workspace**.

---

## Documentation & Prompt Templates

- **คู่มือใช้งานฉบับภาษาไทย:** [docs/GUIDE_TH.md](docs/GUIDE_TH.md)
- **Workflow Architecture & JSON Contracts:** [docs/WORKFLOW_ARCHITECTURE.md](docs/WORKFLOW_ARCHITECTURE.md)
- **Tool Compatibility & Verification Matrix:** [docs/COMPATIBILITY_MATRIX.md](docs/COMPATIBILITY_MATRIX.md)
- **Ready-to-Use Prompt Templates (`refs/`):**
  - [refs/01_prompt_v1_create.md](refs/01_prompt_v1_create.md) — Create a new V1 video from voiceover/script + reference videos
  - [refs/02_prompt_v2_upgrade.md](refs/02_prompt_v2_upgrade.md) — V2 revision & upgrade using timestamped notes (`--changed-beats`)
  - [refs/03_prompt_capcut_dual_output.md](refs/03_prompt_capcut_dual_output.md) — Dual-Output mode for existing CapCut Drafts (MP4 + cloned V2 Draft + Camera Motion)
  - [refs/04_prompt_media_research.md](refs/04_prompt_media_research.md) — Public media research & `beat_request.json` guide
  - [refs/beat_request.example.json](refs/beat_request.example.json) — Example JSON input for `media-research plan-build`

---

## License
MIT — see [LICENSE](LICENSE).
