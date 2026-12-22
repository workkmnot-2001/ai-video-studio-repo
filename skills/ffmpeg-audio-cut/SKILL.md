---
name: ffmpeg-audio-cut
description: Offline video/audio cutting, silence detection, Thai/English word-level transcription (faster-whisper large-v3-turbo CUDA/CPU), Intelligent Sound Design (sound-director + master-audio -14 LUFS + stems + denoise), beat-sync analysis (librosa), earshot SFX, and non-destructive CapCut Desktop 10.x / NLE (FCPXML/OTIO/EDL) export.
---

# Offline Video Editing, Intelligent Sound Design & Hybrid Export (v2.0)

## Environment Paths (Windows)
- **Workspace**: `%USERPROFILE%\.gemini\antigravity\scratch\video-studio`
- **Python venv**: `%USERPROFILE%\.gemini\antigravity\scratch\video-studio\.venv\Scripts\python.exe`
- **Scripts**: `%USERPROFILE%\.gemini\antigravity\scratch\video-studio\scripts\`
- **CapCut Drafts**: `%LOCALAPPDATA%\CapCut\User Data\Projects\com.lveditor.draft`
- **Hardware**: Auto-detects NVIDIA CUDA GPU (`h264_nvenc`, `faster-whisper` CUDA `int8_float16`) and falls back cleanly to CPU (`libx264` / `int8`).
- **Policy**: 100% local offline by default (zero mandatory API keys).

## Step 1: Speech, Audio Analysis & Intelligent Sound Direction

1. **Thai/English word-level speech transcription (`whisper-local`)**:
   ```powershell
   whisper-local input.mp4 --language th --out-dir exports
   ```
2. **Silence detection → `cut_plan.json` (`silence_cut.py`)**:
   ```powershell
   $py = '%USERPROFILE%\.gemini\antigravity\scratch\video-studio\.venv\Scripts\python.exe'
   & $py '%USERPROFILE%\.gemini\antigravity\scratch\video-studio\scripts\silence_cut.py' input.mp4 --noise-db -32 --min-silence 0.5
   ```
3. **Intelligent Sound Direction (`sound-director`)**:
   Analyzes VO pauses, emphasis peaks, noise floor, dynamic range, BGM BPM/energy, and speech-masking risk; plans restrained contextual SFX (`sound_plan.json` — anti-whoosh-spam, natural silence, smooth ending fades):
   ```powershell
   sound-director --vo voice.mp3 --bgm bgm.wav --beat-plan beat_plan.json --out exports\sound_plan.json
   ```
4. **Audio mastering to `-14.0 LUFS` / `-1.5 dBTP` + optional denoise & separate stems (`master-audio`)**:
   ```powershell
   master-audio --vo voice.mp3 --bgm bgm.wav --bgm-db -17 --sfx whoosh.wav@3.0:-14 --denoise --stems-dir exports\stems --out exports\master.wav
   ```
   - Never overprocess natural speech; preserve emotional dynamics and speaker identity.
   - Avoid whoosh-on-every-cut, impact-on-every-keyword, excessive bass, typing SFX without typing, or abrupt BGM endings.
5. **Music beat analysis (`beat_sync.py`) & local SFX (`earshot`)**:
   - `& $py '%USERPROFILE%\.gemini\antigravity\scratch\video-studio\scripts\beat_sync.py' music.mp3 --out exports\beats.json`
   - `& $py -m earshot make "soft subtle click" -o exports\sfx_click.wav`

## Step 1.5: Smart Public Media Research (Auto-Trigger)
Invoke `media-research` / `media-library` automatically after transcript & Creative Director beat planning whenever story beats lack visuals (search local library first; skip with `--skip-research` if footage is complete; use `--changed-beats` for revisions).

## Step 2: Choose Export Mode (Hybrid)
- **Mode A — Final MP4**: `silence_cut.py --render-mp4` or FFmpeg (`-c:v h264_nvenc -preset p4 -cq 20` / `libx264 -crf 18`, `-c:a aac -b:a 192k -movflags +faststart`).
- **Mode B1 — CapCut Desktop Draft (`export_draft.py`, non-destructive)**:
  ```powershell
  & $py '%USERPROFILE%\.gemini\antigravity\scratch\video-studio\scripts\export_draft.py' `
    --plan exports\input.cut_plan.json --srt exports\input.srt `
    --sfx exports\sfx_whoosh.wav@2.5 --overlay exports\remotion_overlay.mov@0.0 `
    --target capcut --name MyProject
  ```
  - Always create a NEW draft prefixed `AI_` (never overwrite pre-existing user CapCut drafts).
- **Mode B2 — Premiere Pro / DaVinci Resolve (`FCPXML` / `OTIO` / `EDL` + `.srt`)**: `--target nle`.

### CapCut Desktop 10.x Technical Guardrails & Verified Gotchas
- **Close-Before-Write**: Always confirm `CapCut.exe` is closed before creating, patching, or registering any draft (`CapCut` overwrites `draft_content.json` on exit).
- **Safe Non-Destructive Patching**: Back up `draft_content.json` first, detect tracks dynamically by material/asset path (never hardcoded track index), preserve all user tracks (`filter`, `adjust`, `effect`, `Compound clips`, custom keyframes), and **never place clips into an empty locked Main Track (`Track 0`, `attribute = 4`)**.
- **Layer Visibility (`render_index`)**: Set `"render_index_track_mode_on": true` and assign ascending `render_index` bottom-to-top (`speaker = 1`, `chart = 2`, `broll = 3`, `backdrop = 4`, `overlays = 5+`, `filter/adjust = 10000+`, `text = 14000+`).
- **Independent Thai Subtitles**: Set `"type": "text"`, `config.subtitle_sync = false`, and explicit Windows font metadata (`font_path`, `font_title`, `fonts[]`). Avoid missing glyphs (`→`, `⚠`) in `LINE Seed Sans TH App` (use SVG icons or `•` / `>`).
- **Keyframe Gotcha (`pyCapCut`)**: `KeyframeProperty.uniform_scale` writes only `KFTypeScaleX`; whenever scale keyframes are intentionally requested, clone `KFTypeScaleX` → `KFTypeScaleY` with fresh UUIDs, set `uniform_scale: {"on": true, "value": 1.0}`, and inset `time_offset` ~120 ms from clip edges so diamonds (`◆`) stay visible.
- **Smooth Scrubbing & Alpha Overlays**: Re-encode high-GOP source recordings with `-g 15 -bf 0 -tune fastdecode` (`_fastseek.mp4`). Render Remotion transparent overlays with `--codec=prores --prores-profile=4444 --image-format=png --pixel-format=yuva444p10le`.

## Pairing with `watch` & `reference-analyze`
Use `watch` (`WATCH_ENGINE=local`, `WATCH_WHISPER_BACKEND=none`) for URL download/frames and `reference-analyze` for real frame/audio style profiling. Never install WhisperX — use `whisper-local` (`faster-whisper large-v3-turbo`).
