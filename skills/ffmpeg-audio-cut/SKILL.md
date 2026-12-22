---
name: ffmpeg-audio-cut
description: Offline video/audio cutting, silence detection, Thai/English word-level transcription (faster-whisper large-v3-turbo CUDA), beat-sync analysis (librosa), earshot SFX/listening, and hybrid export to either final MP4 (h264_nvenc), non-destructive CapCut Desktop drafts (pyCapCut), or NLE timelines (FCPXML/OTIO/EDL + SRT). Use for any offline video editing, auto-cut, subtitle, or CapCut draft workflow.
---

# Offline Video Editing, Audio Cutting & Hybrid Export

## Environment Paths (Windows)
- **Workspace**: `%USERPROFILE%\.gemini\antigravity\scratch\video-studio`
- **Python venv**: `%USERPROFILE%\.gemini\antigravity\scratch\video-studio\.venv\Scripts\python.exe`
- **Scripts**: `%USERPROFILE%\.gemini\antigravity\scratch\video-studio\scripts\`
- **Exports**: `%USERPROFILE%\.gemini\antigravity\scratch\video-studio\exports\`
- **CapCut Drafts**: `%LOCALAPPDATA%\CapCut\User Data\Projects\com.lveditor.draft`
- **Hardware**: Auto-detects NVIDIA CUDA GPU (`h264_nvenc` via FFmpeg; `faster-whisper` CUDA `int8_float16`) and falls back cleanly to CPU (`libx264` / `int8`) when CUDA is absent.
- **Policy**: 100% offline by default (do NOT require `GEMINI_API_KEY`).

## Step 1: Listen & Analyze Audio (Pick What You Need)

1. **Silence detection → `cut_plan.json` (fast, zero-AI)**
   ```powershell
   $py = '%USERPROFILE%\.gemini\antigravity\scratch\video-studio\.venv\Scripts\python.exe'
   & $py '%USERPROFILE%\.gemini\antigravity\scratch\video-studio\scripts\silence_cut.py' input.mp4 --noise-db -32 --min-silence 0.5
   ```
   Add `--render-mp4 exports\out.mp4` for instant Auto-Cut using `h264_nvenc`.

2. **Thai/English speech + word timestamps (`faster-whisper large-v3-turbo`, CUDA auto-detect + CPU fallback)**
   ```powershell
   & $py '%USERPROFILE%\.gemini\antigravity\scratch\video-studio\scripts\whisper_cut.py' input.mp4 --language th --out-dir exports
   ```
   Outputs `<name>.srt` and `<name>.transcript.json` (word-level timestamps for pruning filler words, retakes, or driving karaoke highlights in Remotion/HyperFrames).

3. **Audio mastering to `-14.0 LUFS` (`master_audio.py`)**
   ```powershell
   & $py '%USERPROFILE%\.gemini\antigravity\scratch\video-studio\scripts\master_audio.py' --vo voice.mp3 --bgm bgm.wav --sfx whoosh.wav@3.0:-14 --out exports\master.wav
   ```

4. **Music beat/onset detection (`librosa`)**
   ```powershell
   & $py '%USERPROFILE%\.gemini\antigravity\scratch\video-studio\scripts\beat_sync.py' music.mp3 --out exports\beats.json
   ```

5. **Sound effects & audio critique (`earshot` CLI / MCP)**
   - Generate SFX locally: `& $py -m earshot make "a soft whoosh transition" -o exports\sfx_whoosh.wav`
   - Listen/describe/sync/critique audio via `earshot` MCP tools or `earshot` skill.

## Step 1.5: Public Media Research & Download (Auto-Trigger Before Assembly)
- Whenever a video edit has uncovered story beats (missing B-roll, real article screenshots, or subject stills), invoke the global **`media-research`** skill (`%USERPROFILE%\.gemini\config\skills\media-research\SKILL.md` / `scripts\media_research.py`) **automatically after Whisper/script analysis and before scene assembly** (zero API keys, no login).
- Skip external calls completely if all footage is supplied or the user skips research; on revisions use `--changed-beats` to preserve locked shots and unchanged assets.
- Consume the resulting `assets/scene_XX/*`, `credits.json` (on-screen credits OFF by default), and `media_plan.json` directly in FFmpeg, Remotion, or HyperFrames assembly.

## Step 2: Choose Export Mode (Hybrid)

Ask or match the user's request per video:

- **Mode A — Auto-Cut → Final MP4 (fast, turnkey)**
  Use `silence_cut.py --render-mp4` or FFmpeg filtergraph (`-c:v h264_nvenc -preset p4 -cq 20 -c:a aac -b:a 192k -movflags +faststart`).

- **Mode B1 — CapCut Desktop Draft (`pyCapCut`, non-destructive)**
  ```powershell
  & $py '%USERPROFILE%\.gemini\antigravity\scratch\video-studio\scripts\export_draft.py' `
    --plan exports\input.cut_plan.json `
    --srt exports\input.srt `
    --sfx exports\sfx_whoosh.wav@2.5 `
    --overlay exports\remotion_overlay.mov@0.0 `
    --target capcut --name MyProject
  ```
  - **Safety rule**: ALWAYS create a new draft folder prefixed with `AI_` (never modify or overwrite pre-existing user CapCut drafts).
  - Non-destructive: every video segment references the original source file (`source_timerange`/`target_timerange`) so cuts can be dragged/adjusted inside CapCut.
  - Render transparent Motion Graphics overlays as `ProRes 4444 (.mov)` or `WebM VP9 alpha (.webm)` before adding via `--overlay`.

### CapCut Desktop 10.x Technical Guardrails & Verified Gotchas
- **Close-Before-Write**: Always confirm `CapCut.exe` is closed before creating, patching, or registering any draft (`CapCut` overwrites `draft_content.json` on exit).
- **Safe Non-Destructive Patching**: Never overwrite pre-existing drafts. When patching a user-edited draft, back up `draft_content.json` first, detect tracks dynamically by material/asset path (never hardcoded track index), preserve all user tracks (`filter`, `adjust`, `effect`, `Compound clips`, custom keyframes), and **never place clips into an empty locked Main Track (`Track 0`, `attribute = 4`)**.
- **Layer Visibility (`render_index`)**: Set `"render_index_track_mode_on": true` and assign ascending `render_index` bottom-to-top (`speaker = 1`, `chart = 2`, `broll = 3`, `backdrop = 4`, `overlays = 5+`, `filter/adjust = 10000+`, `text = 14000+`) so moved overlay tracks are never hidden behind the speaker track.
- **Independent Thai Subtitles**: Set `"type": "text"`, `config.subtitle_sync = false`, and explicit Windows font metadata (`font_path`, `font_title`, `fonts[]`) so CapCut never links captions via "Apply to all main captions" or falls back to `System` font. Avoid missing glyphs (`→`, `⚠`) in `LINE Seed Sans TH App` (use SVG icons or `•` / `>`).
- **Keyframe Gotcha (`pyCapCut`)**: `KeyframeProperty.uniform_scale` writes only `KFTypeScaleX`; whenever scale keyframes are intentionally requested, clone `KFTypeScaleX` → `KFTypeScaleY` with fresh UUIDs, set `uniform_scale: {"on": true, "value": 1.0}`, and inset `time_offset` ~120 ms from clip edges so diamonds (`◆`) stay visible.
- **Smooth Scrubbing & Alpha Overlays**: Re-encode high-GOP source recordings with `-g 15 -bf 0 -tune fastdecode` (`_fastseek.mp4`) to eliminate CapCut scrub lag. Render Remotion transparent overlays with `--codec=prores --prores-profile=4444 --image-format=png --pixel-format=yuva444p10le`.

- **Mode B2 — Premiere Pro / DaVinci Resolve (`FCPXML` / `OTIO` / `EDL` + `.srt`)**
  ```powershell
  & $py '%USERPROFILE%\.gemini\antigravity\scratch\video-studio\scripts\export_draft.py' `
    --plan exports\input.cut_plan.json `
    --srt exports\input.srt `
    --target nle --name MyProject
  ```
  Use as universal standards-based handoff (and fallback if a newer CapCut version changes draft schema).

## Notes on Windows Shell
- Unlock PowerShell scripts once (`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`), or use `.cmd` wrappers (`npm.cmd`, `npx.cmd`, `whisper-local`, `master-audio`).
- Recommended Thai fonts: `LINE Seed Sans TH`, `IBM Plex Sans Thai`, `Prompt`, `Anuphan`, `Tahoma`, `Leelawadee UI`.

## Pairing with `watch` (`bradautomates/claude-video`)
- Use `watch` (`~/.gemini/config/skills/watch`) to inspect reference URLs (YouTube/TikTok/IG/Loom via `yt-dlp`) or QA rendered outputs by extracting scene-aware keyframes and native free captions (`WATCH_ENGINE=local`, `WATCH_WHISPER_BACKEND=none`).
- If a video has no native captions in `watch`, do **not** install WhisperX — transcribe it locally with `whisper_cut.py` (`large-v3-turbo`, CUDA auto-detect + CPU fallback) instead.
