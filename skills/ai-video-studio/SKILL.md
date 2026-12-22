---
name: ai-video-studio
description: All-in-one local AI video editing & motion graphics orchestrator (zero API keys, no logins). Unifies reference analysis (watch), Thai/English word-level Whisper CUDA transcription (ffmpeg-audio-cut), automatic public media research & attribution (media-research), Remotion/HyperFrames/FFmpeg motion graphics (motion-graphics-router), local SFX/BGM mastering at -14 LUFS (earshot), real-frame QC, and V2 timestamped revisions across any project.
---

# AI Video Studio — Unified Local Editing Workflow

Single entry-point Global Skill for creating, assembling, and upgrading videos (9:16 Reels/Shorts/TikTok or 16:9 YouTube) 100% locally with zero API keys, zero logins, and zero duplicate tool installs.

## Child Skills & Existing Shared Runtimes (Reuse Only — Never Reinstall)
- **Analyze Reference**: `watch` (`%USERPROFILE%\.gemini\config\skills\watch\SKILL.md`, `WATCH_ENGINE=local`)
- **Audio, Whisper CUDA & Cuts**: `ffmpeg-audio-cut` (`%USERPROFILE%\.gemini\config\skills\ffmpeg-audio-cut\SKILL.md`)
- **Hybrid Creator CapCut Handoff**: `hybrid-creator-capcut` (`%USERPROFILE%\.gemini\config\skills\hybrid-creator-capcut\SKILL.md`)
- **Public Media Research**: `media-research` (`%USERPROFILE%\.gemini\config\skills\media-research\SKILL.md`)
- **Motion Graphics Engines**: `motion-graphics-router` (`remotion-best-practices`, `hyperframes`, `Manim`, `FFmpeg`)
- **Local Sound Design**: `earshot` MCP / CLI + `FFmpeg` two-pass `loudnorm`
- **Shared Python Venv (CUDA auto-detect + CPU fallback)**: `%USERPROFILE%\.gemini\antigravity\scratch\video-studio\.venv\Scripts\python.exe`
- **Shared Scripts**: `%USERPROFILE%\.gemini\antigravity\scratch\video-studio\scripts\` (`whisper_cut.py`, `silence_cut.py`, `beat_sync.py`, `export_draft.py`, `media_research.py`, `master_audio.py`, `qc_frames.py`)
- **CLI Shims on User PATH**: `whisper-local`, `media-research`, `master-audio`, `qc-frames`, `watch-video`, `hyperframes`, `ffmpeg`, `ffprobe`, `yt-dlp`, `npm`, `npx`

---

## Core Craft Principles (Design First, Anti-AI Slop)
- **Design first, code second**: Listen to the narration, identify each beat's purpose, choose one clear focal point, and then pick the right medium. Let shots breathe; use motion graphics, split screens, UI, VFX, SFX, and cutaways only when they clarify a point or create an intentional emotional beat. The user's active creative brief always overrides defaults.
- **Anti-AI Slop Review**:
  - Ask what the viewer should notice and what the visual adds to the voice. If a graphic could fit an unrelated script unchanged, redesign it around the specific subject or remove it.
  - Avoid generic dashboards, empty cards, fake commands, decorative clicks, unrelated stock footage, redundant text, arbitrary glow, and repeated animation presets. Keep functional UI and expressive effects only where the story calls for them.
  - **No Static Single-Frame Box Trap**: Never lock the whole video inside one frozen outer frame/skin (e.g. a static device/console/card occupying >50% of the screen while only swapping an inner box like PowerPoint). Translate moodboards (Hardware, NLE, Editorial, 3D) into **multi-angle cinematography** (Macro Close-up → Zoom-Through into full-screen content → Angle Cut → Pull-back Reveal) so primary visuals breathe full-screen.
  - **No Fake Flat-CSS Photorealistic 3D/Hardware**: Do not force plain CSS `linear-gradient`/`box-shadow` to imitate photorealistic 3D/industrial hardware materials across an entire video. Use real rendered assets/3D/Blender/Manim, clean editorial vector craft, or brief macro accents rather than flat CSS skins.
  - Prefer real project media, genuine interface details, and original visual compositions. Reuse verified assets first; for missing media, use authorized research tools, verify usage rights, and record sources. Never fabricate results, citations, or screenshots; label illustrative data clearly.
  - Match light, shadow, scale, perspective, and occlusion across layers; give moving objects believable weight; time reveals to spoken emphasis and gestures; carry actions across cuts; use silence/holds intentionally while keeping dialogue intelligible.

---

## Standard End-to-End Pipeline (V1 Build)

Execute stages in order without asking for routine confirmations; stop and ask only if a required brand asset/logo is missing or a genuine blocker occurs.

### 1. Analyze Reference & Voiceover
1. Inspect supplied reference video(s) with `watch` (or FFmpeg contact sheets) to extract color palette, typography hierarchy, pacing (1–3s visual beats), masked/kinetic text treatments, and transitions. Adapt layout cleanly if target aspect ratio differs (e.g., 9:16 ↔ 16:9).
2. Transcribe voiceover or talking-head footage locally with word-level timestamps (`faster-whisper large-v3-turbo` on CUDA):
   ```powershell
   whisper-local "<voiceover_or_video>" --language th --out-dir "<work_dir>"
   ```
   *(Use `--language auto` or `en` when appropriate.)*

### 2. Plan Word-Synced Scene Timeline
- Group SRT/Whisper fragments into meaningful spoken ideas (do not force 1 asset per subtitle line).
- Map exact `timeline_start` / `timeline_end` so every headline, UI interaction, and cut lands **on the spoken word**.
- Identify supplied/locked local shots vs uncovered beats.

### 3. Public Media Research & Download (Auto-Trigger Before Assembly)
- **Automatically run `media-research`** once before scene assembly whenever beats lack visuals (images, news/article JS screenshots, muted public video B-roll):
  ```powershell
  media-research plan-build --request beat_request.json --project-dir "<project_dir>"
  ```
- **Skip rule**: If all footage is supplied or the user skips research, make **0 external calls** (`--skip-research`).
- **Revision rule**: Pass `--changed-beats beat_id_1,...` to reuse valid assets and preserve locked shots.
- **Verification & Attribution**: Visually inspect every downloaded image, screenshot, and sampled video frame before accepting. Store accepted files under `assets/scene_XX/001_<slug>.<ext>`, keep per-scene `credits.json` with original publisher/watch page `source_url` (never temporary CDN URLs), leave `auto_credit_overlay: false` unless requested, and keep `media_plan.json` linked to the real scene builder.
- **Safety**: Strictly anonymous (no API keys, no cookies, no logins). Immediately skip paywalls, CAPTCHAs, Cloudflare challenges, or DRM without bypassing. Never invent fake logos, statistics, or article text.

### 4. Build Motion Graphics & Scene Assembly
- Choose engine via `motion-graphics-router` (default **Remotion** for word-synced Reels/YouTube with React + `media_plan.json` consumption, **HyperFrames** for HTML/CSS/GSAP, **FFmpeg** for fast cuts, or **CapCut/FCPXML/OTIO** via `export_draft.py` when NLE handoff is requested).
- **Dual-Output Safe Mode (when requested with existing CapCut Drafts or clips)**: Never overwrite the original draft. Clone/create a **new separate draft** (e.g., `AI_<name>_V2`) with layered editable tracks (talking-head + transparent ProRes 4444 `.mov` motion overlays + public media B-roll + SFX + keyframed camera motion) **AND** render a finished, ready-to-upload **60fps MP4** (`-14 LUFS`) in `exports/`.
- **Visual Craft Standards**:
  - **Show, don't just write**: Use official SVG/PNG logos, real UI/browser mockups, real public screenshots/B-roll, or clean studio visuals instead of plain text slides.
  - **Zero dead-air transitions**: Overlap `<Sequence>` windows during wipes, iris morphs, or depth-of-field dissolves so no blank/empty transition frame ever appears.
  - **No Hard-Cut Slide-Flipping & Zero Duplicate Copy**: Every beat/headline/screen change must use intentional motion or overlapping transitions (never abrupt PowerPoint-like text swaps), and never repeat the same headline or CTA in two separate zones on the same frame.
  - **Camera Motion Choreography**:
    - *Remotion / HyperFrames*: Apply subtle intentional camera moves (`scale` push-in `1.00 → 1.06`, gentle Ken Burns pan on stills/screenshots, macro zoom-in on UI clicks/headlines, spring whip-pan/zoom cuts, and subtle 2.5D perspective drift) with eased curves — never constant shaky motion or motion sickness.
    - *CapCut Desktop Drafts (`draft_content.json`)*: Add smooth keyframed punch-in (`100% → 108%` on hook/emphasis beats), slow push-in (`100% → 105%` across talking-head segments), and Ken Burns pan/zoom on B-roll/image overlay tracks **while preserving the base `clip.crop` framing and safe anchor** (adjust only keyframes/scale within safe bounds).
  - **Thai Typography Safety**: Embed local Thai fonts (`LINE Seed Sans TH`, `IBM Plex Sans Thai`, `Prompt`, `Anuphan`, or `Tahoma`) and add generous vertical mask padding (`paddingTop >= 20px`) so stacked Thai tone marks (`ั่`, `ี่`, `ึ`) never clip.
  - **No persistent full-video subtitles** unless the user explicitly asks for them.
  - **Restrained polish**: Smooth springs, subtle 2.5D perspective, clean negative space, one clear focal point per beat — no cheap neon glow or clutter.

### 5. Sound Design & Audio Mastering
- Keep original voiceover crystal clear and 0 ms in sync (gentle highpass `80 Hz`, light presence EQ, gentle compression).
- Layer mood-matched local BGM (`earshot` and/or local synthesis) with **sidechain ducking** (`sidechaincompress`) under voiceover so music lifts subtly in pauses.
- Place subtle `earshot` SFX only on key moments (opening hit, transitions, UI clicks, completion chime, toggle snap) — never stack effects.
- Master with two-pass FFmpeg `loudnorm` to **`-14.0 LUFS`**, True Peak **`-1.5 dBTP`** (zero clipping) using the reusable CLI:
  ```powershell
  master-audio --vo "<voiceover>" --bgm "<bgm>" --sfx "<hit.wav@0.0:-14>" --out "master_mix.wav"
  ```

### 6. Render & Real-Frame Quality Control (Mandatory)
1. Typecheck (`npx tsc --noEmit`) and render final MP4 (`1080×1920` or `1920×1080`, `60 fps`, `H.264 CRF 18`, `AAC 48 kHz 192k`).
2. Verify streams, loudness, and extract 2 fps contact sheets + key beat/transition PNGs in one command:
   ```powershell
   qc-frames "<rendered.mp4>" --timestamps "0.5,3.18,6.10" --out-dir "<qc_dir>"
   ```
3. **Visually inspect real rendered frames and playback at phone size with sound** for:
   - Focal hierarchy, pacing, repeated layouts, and motion continuity
   - Blank or abrupt transition frames
   - Overlapping or clipped text / Thai tone marks / platform safe zones
   - Misaligned cursors, lighting/perspective mismatches, unblended image edges, or cropped ad banners
   - Wrong logos, unverified claims/stats, cluttered screens, or audio/video desync
   - **Static-Box / Cramped-Content FAIL Gate**: When auditing 2 fps contact sheets, automatically treat the render as **FAIL (must redesign before delivery)** if the outer frame/layout stays visually static for >2 consecutive scenes, if primary content is cramped into <50% of the canvas inside decorative chrome, or if identical headline copy repeats on the same frame
   - Side-by-side comparison against any available references
4. Fix every weak shot or defect found, re-render, re-inspect affected frames, report what was verified and any remaining issues, and clean up disposable temp files.

---

## V2 Upgrade / Revision Mode
When the user provides timestamped feedback (e.g., `[0:03] ...`, `[0:12] ...`) or asks for a V2 upgrade:
1. Audit the current render via 2 fps contact sheets + user notes.
2. Fix every noted timestamp first, then elevate visual cleanliness (stronger focal point, more negative space, tighter word-synced pacing, smoother springs/2.5D motion, `-14 LUFS` audio).
3. Reuse unchanged researched media via `media-research plan-build --changed-beats ...` and preserve locked shots.
4. Re-render, inspect real frames across all changed timestamps, and report the final MP4 path, changes made, and checks verified.
