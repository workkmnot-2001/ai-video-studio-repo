# Workflow Architecture & Data Contracts

## End-to-End Local Pipeline

```mermaid
flowchart TD
    IN["Inputs: Voiceover / Talking-Head MP4 / CapCut Draft + Optional Reference Videos"]
    REF["1. Reference Analysis<br/>watch / FFmpeg contact sheets"]
    WH["2. Speech Timing<br/>whisper_cut.py (faster-whisper large-v3-turbo CUDA)"]
    PLAN["3. Beat Planning<br/>Group SRT into spoken ideas -> beat_request.json"]
    MR["4. Public Media Research (Auto-Trigger)<br/>media_research.py -> assets/scene_XX/ + credits.json + media_plan.json"]
    BUILD["5. Scene Assembly & Camera Motion<br/>Remotion / HyperFrames / FFmpeg / CapCut Dual-Output"]
    AUD["6. Sound Design & Master<br/>earshot SFX + sidechain ducked BGM + 2-pass loudnorm (-14 LUFS)"]
    QC["7. Real-Frame QC & V2 Revision<br/>2 fps contact sheets + key transition frames -> Fix & Re-render"]

    IN --> REF & WH
    REF & WH --> PLAN
    PLAN -->|"Uncovered beats"| MR
    PLAN -->|"All supplied / skip (0 calls)"| BUILD
    MR -->|"Visual inspection passed"| BUILD
    BUILD --> AUD --> QC
```

---

## Project Asset & Attribution Contracts

### Folder Convention
```text
<project_dir>/
├── beat_request.json
├── media_plan.json
├── assets/
│   ├── credits.json                        # Combined project credit index
│   ├── scene_01/
│   │   ├── 001_<slug>.jpg
│   │   ├── 002_<slug>.png
│   │   └── credits.json                    # Per-scene attribution
│   └── scene_03/
│       ├── 004_<slug>.mp4
│       └── credits.json
└── exports/
    └── final_output.mp4
```

### `credits.json` Schema
- `source_url` **must** be the original publisher article or watch page URL (never a temporary CDN link).
- `auto_credit_overlay` defaults to `false` so creators add on-screen credits manually unless explicitly enabled.

```json
[
  {
    "file": "assets/scene_01/002_thai_ai_news_headline.png",
    "media_type": "screenshot",
    "source_name": "Publisher Name",
    "title": "Actual Article Headline",
    "source_url": "https://example.org/original-article"
  }
]
```

### `media_plan.json` Schema
Single source of truth consumed by Remotion / HyperFrames / FFmpeg scene builders:
- Top-level fields: `schema_version`, `time_unit` (`"seconds"`), `fps`, `auto_credit_overlay` (`false`), `external_calls`, `placements[]`, `failures[]`.
- Each placement entry includes:
  - `sequence` (1..N in viewing order, independent of download order)
  - `scene_id`, `beat_id`, `asset_id`
  - `file` (project-relative forward-slash path, or `null` on fallback/skip)
  - `media_type` (`image` | `screenshot` | `video`)
  - `timeline_start`, `timeline_end`, `start_frame`, `end_frame`
  - `source_in`, `source_out`
  - `layer`, `crop_mode`, `placement_reason`
  - `credit_ref`, `status` (`READY` | `REUSED` | `SUPPLIED_LOCAL` | `SKIPPED_EXPLICIT` | `FALLBACK_LOCAL`), `locked`

---

## Audio Mastering Spec
- **Voiceover**: Gentle `highpass=f=80`, subtle presence EQ (`3.2 kHz`, `+1.5 dB`), light compression (`ratio 2.2`, `threshold -18 dB`), `0 ms` offset.
- **BGM**: Sidechain-ducked beneath voiceover (`sidechaincompress`), breathing up gently during pauses.
- **SFX**: Tasteful key-moment hits only (title reveal, scene whoosh, UI click, completion chime, toggle snap); no effect stacking.
- **Loudness**: Two-pass FFmpeg `loudnorm` targeting **`I = -14.0 LUFS`**, **`TP <= -1.5 dBTP`** (zero clipping), `48 kHz` stereo.
