# Default Production Pipeline, Folder Hygiene & V2 Repair

On-demand reference for `/ai-video-studio`. Load when executing production steps, setting up a project folder, upgrading CapCut drafts, mastering audio, running QC, or applying V2 revisions.

---

## Project Folder-First & Per-Project Handoff Rule (Mandatory Before Step 1)
- **Resolve Target Root Dynamically (Never Hardcode):**
  1. If the user specifies a folder/drive path (e.g., `D:\<chosen_folder>`), use that as `<target_root>`.
  2. Otherwise, use the current active workspace root as `<target_root>`.
- **New Project / New Chat:** Before creating, downloading, transcribing, rendering, or writing any files, ALWAYS verify whether a dedicated `<project_dir>` already exists for this task.
  - If starting a new project/chat without an existing project folder, **create `<target_root>\<project_slug>\` first** using this clean subfolder layout (create subfolders as needed):
    - `source\` — original untouched video/audio files
    - `work\transcripts\` — `.transcript.json`, `.cut_plan.json`, and `*_fastseek.mp4` proxy files
    - `work\subs\` — `.srt`, `.cut_synced.srt`, `.vertical_9x16.srt`
    - `work\plans\` — `reference_profile.json`, `creative_brief.json`, `beat_plan.json`, `storyboard.json`, `visual_direction.json`, `edit_decisions.json`, `sound_plan.json`
    - `work\logs\` — verbose CLI/FFmpeg/Whisper/Remotion stdout logs (keeps chat context clean)
    - `out\` — final rendered exports
    - `handoffs\` — `<slug>.md` continuation summaries
  - **Never write loose output videos, temp scripts, subtitles, assets, or JSON plans directly into `<target_root>\` or the top level of `<project_dir>\`.**
- **Per-Project Handoffs:** Whenever saving a handoff / continuation summary markdown, **save it inside that project's folder** (`<project_dir>\handoffs\<slug>.md`) — never in a shared root `<target_root>\handoffs\` folder.
- **Storage Hygiene & Anti-Bloat Rule (Prevent GB Sprawl):**
  - Keep **only the active/latest** transparent overlay kit (`.mov` ProRes 4444) per project. Never leave duplicate superseded overlay rounds (`capcut_overlays`, old `production_*\capcut_overlays`) piled up on disk.
  - Default transparent graphic overlays (text, badges, cards, simple UI) to **30 fps** unless 60 fps is explicitly required for high-motion sync — cuts ProRes 4444 disk usage roughly in half.
  - **Safe Cleanup Before Deleting:** Before deleting any old kit or temp folder, always audit CapCut draft JSONs (`draft_content.json`, `draft_meta_info.json`, etc.) so referenced media (`assets`, `audio`, `elements_video_kit`, `bgm`, `sfx`) is never broken.
  - After final delivery is approved, proactively offer to remove unreferenced intermediate render caches (`previews`, superseded `capcut_overlays`) while preserving `source\`, `out\`, `handoffs\`, and active draft dependencies.
- **Existing Projects:** Reuse the existing project folder and layout when continuing a legacy job, and never rename/move existing files or folders that CapCut/Premiere projects reference.

---

## Default Production Pipeline (Resumable via `project_manifest.json`)

> **Context Efficiency Tip:** Redirect verbose CLI logs into `<project_dir>\work\logs\*.log` (`*>&1 | Out-File ...` or `2> ...`), pass JSON file paths directly between scripts, and avoid reading full raw JSON dumps into chat.

1. **Inspect Project & Load Style Memory**: Check local assets, protect all original media & CapCut drafts, resolve preferences (`style-memory resolve`).
2. **Deep Reference Analysis** *(when reference(s) provided — good candidate for subagent isolation)*:
   ```powershell
   reference-analyze analyze "<ref.mp4>" --role general --out "<project_dir>\work\plans\reference_profile.json"
   ```
   Supports multi-reference role merging (`typography`, `motion`, `color`, `sound`, `rhythm`) without cloning protected scenes.
3. **Speech Transcription & Alignment** *(when speech audio exists)*:
   ```powershell
   whisper-local "<voiceover_or_video>" --language th --out-dir "<project_dir>\work\transcripts"
   ```
   After generating subtitles (`.srt`, `.cut_synced.srt`, `.vertical_9x16.srt`), move them into `<project_dir>\work\subs\` so `<project_dir>\` stays clean.
4. **Creative Director & Semantic Beat Planning** *(mandatory before assembly)*:
   ```powershell
   creative-director --project-dir "<project_dir>\work\plans" --transcript "<project_dir>\work\transcripts\<name>.transcript.json" --aspect 9:16 --quality-mode BALANCED
   ```
   Produces `creative_brief.json`, non-uniform semantic `beat_plan.json`, `storyboard.json`, `visual_direction.json`, `edit_decisions.json`, and resumable `project_manifest.json` (pass `--resume` after interruption).
5. **Smart Media Research & Local Library** *(auto-triggered only for uncovered beats — good candidate for subagent isolation)*:
   - Search local project assets and `media-library index-search` first.
   - Run `media-research plan-build --request beat_request.json --project-dir "<project_dir>"` (use `--skip-research` for 0 external calls; `--changed-beats` for revisions).
   - Evaluate candidates with `media-library evaluate` (resolution, sharpness, crop fit, watermark check, semantic/evidence match, dHash dedup) and index approved files with `media-library index-add`.
6. **Scene Assembly & Motion Graphics**:
   - Route via `motion-graphics-router` (Remotion with `templates/motion/motionPrimitives.ts`, HyperFrames, FFmpeg, Manim, or CapCut via `hybrid-creator-capcut` / `export_draft.py`).
   - Preserve Dual-Output Safe Mode (never overwrite pre-existing CapCut drafts; confirm `CapCut.exe` closed before draft writes).
7. **Intelligent Sound Design & Mastering**:
   ```powershell
   sound-director --vo "<voiceover>" --bgm "<bgm>" --beat-plan "<project_dir>\work\plans\beat_plan.json" --out "<project_dir>\work\plans\sound_plan.json"
   master-audio --vo "<voiceover>" --bgm "<bgm>" --out "<project_dir>\work\audio\master_mix.wav" --stems-dir "<project_dir>\work\audio\stems"
   ```
   Dialogue-first `-14.0 LUFS` / `-1.5 dBTP`, sidechain ducking, anti-whoosh-spam, natural music fades, optional `--denoise` and stems.
8. **Real-Frame Self-Review & Targeted Repair Loop (Mandatory Before Delivery)**:
   ```powershell
   self-review "<rendered.mp4>" --out-dir "<project_dir>\work\qc" --srt "<project_dir>\work\subs\<sub.srt>" --beat-plan "<project_dir>\work\plans\beat_plan.json" --storyboard "<project_dir>\work\plans\storyboard.json" --creative-brief "<project_dir>\work\plans\creative_brief.json" --repair --max-cycles 3
   ```
   - Inspects first/last frames, 2 fps contact sheets, black/frozen/flicker/static-box frames, loudness/clipping, Thai subtitle integrity, factual numbers, and timeline repetition.
   - Outputs `qc_report.json`, `quality_score.json` (separating objective scores from unassessed subjective review — never fabricating scores), `repair_log.json`, and `review_summary.md`.
   - **Tiered Visual Inspection**: Read `review_summary.md` first, then inspect contact sheets with `read_file(..., ImageOptions={MediaResolution: "low" | "medium"})` and escalate to `"high"` only on boundary/flagged frames. Critical errors block delivery regardless of score. If unresolved after 3 cycles, preserve the best verified preview and report remaining issues honestly.

---

## V2 Revision / Targeted Repair Mode
When given timestamped feedback or `--changed-beats`:
1. Audit current output via `self-review` + user notes (read `review_summary.md`, not full raw JSON).
2. Repair only affected beats, preserving locked shots, user CapCut edits, and cached assets (`--changed-beats`).
3. Re-render, re-validate real frames, report verified fixes and remaining limitations, and record only explicitly approved preferences into `style-memory`.
