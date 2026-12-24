# Workflow Architecture & Data Contracts (v3.1)

## Context & Token Efficiency Architecture (v3.1 — Zero Detail Loss)
- **Progressive Disclosure (`skills/ai-video-studio/`):** `SKILL.md` acts as a lean route table (~5.5 KB vs 15.7 KB) and loads only the required on-demand reference modules (`references/craft_and_compositing.md`, `references/style_memory_and_archetypes.md`, `references/production_pipeline.md`) and matching child skill(s).
- **Tiered QC Frame Inspection:** Scan 2 fps contact sheets at `low`/`medium` image resolution first; escalate to `high` only on flagged/boundary frames.
- **Disk-to-Disk Contracts & Log Redirection:** Pass JSON contracts directly between CLIs and route verbose logs to `<project_dir>\work\logs\*.log` instead of flooding chat context.
- **Subagent Context Isolation:** Isolate heavy exploratory/iterative phases (`media_research`, `reference_analysis`, 3-cycle `self-review` repair) in subagents returning only summaries and artifact paths.

## End-to-End Professional Creative Intelligence Pipeline

```mermaid
flowchart TD
    IN["User Request + Voiceover / Video / CapCut Draft / Optional References"]
    MEM["1. Style Memory Resolver<br/>style_memory.py (6-level strict priority, outside repo)"]
    REF["2. Deep Reference Analyzer<br/>reference_analyzer.py (visual, motion, cuts, BPM, multi-ref merge)"]
    WH["3. Speech Transcription<br/>whisper_cut.py (faster-whisper large-v3-turbo CUDA/CPU)"]
    CD["4. Creative Director & Semantic Beats<br/>creative_director.py -> brief, beat_plan, storyboard, manifest"]
    MR["5. Smart Media Research & Local Library<br/>media_library.py + media_research.py (0 calls on --skip-research)"]
    MG["6. Motion Graphics & CapCut/NLE Assembly<br/>Remotion + motionPrimitives.ts / HyperFrames / CapCut Dual-Output"]
    SD["7. Intelligent Sound Design & Mastering<br/>sound_director.py + master_audio.py (-14 LUFS, -1.5 dBTP, stems)"]
    QC["8. Real-Frame Self-Review & Targeted Repair (<=3 cycles)<br/>self_review.py -> qc_report, quality_score, repair_log, review_summary"]

    IN --> MEM & REF & WH
    MEM & REF & WH --> CD
    CD -->|"Uncovered beats"| MR
    CD -->|"All supplied / skip"| MG
    MR -->|"Candidate eval passed"| MG
    MG --> SD --> QC
    QC -->|"Recoverable issue (cycle <= 3)"| QC
```

---

## Quality Modes

| Mode | Creative Planning | Media Research | QC & Repair | Final Export Quality |
| :--- | :--- | :--- | :--- | :--- |
| **`FAST`** | Core brief & semantic beats | Local assets / minimal lookup | Core technical `ffprobe` + loudness | **Never silently degraded** |
| **`BALANCED`** *(default)* | Full brief, storyboard, restraint audit | Local library + contextual public search | Real-frame contact sheets + Anti-AI Slop 2.0 + scoring | Full spec (`60fps`, `-14 LUFS`) |
| **`PROFESSIONAL`** | Deep reference + full storyboard + motion choreography | Full candidate evaluation + local indexing | Expanded temporal QC + up to 3 targeted repair cycles | Full spec + stems / editable CapCut |

---

## Structured JSON Contracts (Validated by `schemas/v2_schemas.json`)

| Artifact | Producer | Purpose |
| :--- | :--- | :--- |
| `creative_brief.json` | `creative_director.py` | Content classification (18+ genres), core message, direction, locked factual numbers, avoid list |
| `beat_plan.json` | `creative_director.py` | Meaning-driven non-uniform beats with narrative roles, visual/camera/sound justification, Thai subtitles |
| `storyboard.json` | `creative_director.py` | Scene-by-scene composition, focal point, camera move, transition |
| `visual_direction.json` | `creative_director.py` | Palette, safe margins (`9:16`, `16:9`, `4:5`, `1:1`), Thai typography rules |
| `edit_decisions.json` | `creative_director.py` | 7-question human editorial judgment log & intentional restraint records |
| `project_manifest.json` | `creative_director.py` | Versioned resumable state (`--resume` after interruption) |
| `reference_profile.json` | `reference_analyzer.py` | Real frame/audio visual, cut rhythm, motion energy, BPM, and multi-ref role merges |
| `media_plan.json` & `credits.json` | `media_research.py` | Sequence-ordered media placements (`--changed-beats` safe) + publisher attribution (`auto_credit_overlay: false`) |
| `sound_plan.json` | `sound_director.py` | VO pauses/emphasis/noise floor, BGM masking audit, anti-spam SFX cue list |
| `qc_report.json` | `self_review.py` / `qc_frames.py` | `ffprobe`, loudness, contact sheets, boundary frames, black/frozen/flicker/static-box/SRT/repetition issues |
| `quality_score.json` | `self_review.py` | 100-point rubric separating objective scores from unassessed subjective review + critical blockers |
| `repair_log.json` & `review_summary.md` | `self_review.py` | Cycle-by-cycle repair ledger (`<=3`) and honest delivery status |

## Private Machine-Local Storage (Outside Tracked Repository)
- `%USERPROFILE%\.gemini\antigravity\scratch\video-studio\memory\style_memory.json` — Personal/brand/client preferences (overridable via `AI_VIDEO_STUDIO_HOME`).
- `%USERPROFILE%\.gemini\antigravity\scratch\video-studio\media_library\library_index.json` — Local verified media index (SHA-256 + dHash dedup, stale pruning, storage limits).
