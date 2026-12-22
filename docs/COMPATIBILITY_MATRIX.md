# Tool Audit & Compatibility Matrix (v2.0)

Reference evaluation matrix for zero-API-key, no-login local video editing, creative intelligence, media research, reference analysis, sound design, and real-frame QC on Windows 11 (`x64`, Python 3.12, Node.js 22+).

## Core & Reused Tools (Verified Installed & Active)

| Capability | Tool / Version | License | Decision | Rationale |
| :--- | :--- | :--- | :--- | :--- |
| Video/Audio Processing, Scene Cuts & Mastering | `FFmpeg / FFprobe 9.1-full_build` | LGPL/GPL | **REUSE** | Probing, scene detection (`scdet`/`select`), black/silence/loudness measurement, sidechain ducking, 2-pass `-14 LUFS` `loudnorm`, `afftdn` denoise, stem export, `h264_nvenc` / `libx264`. |
| Multilingual Speech Transcription | `faster-whisper 1.2.1` + `ctranslate2 4.9.4` | MIT | **REUSE** | Word-level Thai/English timestamps (`large-v3-turbo`); CUDA auto-detect (`int8_float16`) + clean CPU `int8` fallback; FFmpeg audio decode bypasses PyAV 17+ issue. |
| Visual / Frame / Color / Sharpness Analysis | `Pillow 13.0.0` + `numpy 2.5.5` + `scipy 1.18.1` | HPND / BSD | **REUSE + EXTEND** | Powers sharpness (2D Laplacian variance), luminance/contrast/saturation/color-temp, negative-space ratio, perceptual dHash, black/frozen/flicker/static-box detection without heavy CV DLL bloat. |
| Audio & Beat Analysis | `librosa 1.0.1` + `soundfile 0.14.0` + `earshot 1.0.0` | ISC / BSD | **REUSE + EXTEND** | BPM/beat tracking, RMS speech emphasis & noise floor analysis, local SFX synthesis. |
| Multi-Vertical Public Media Search | `ddgs 9.16.1`, `requests`, `beautifulsoup4`, `lxml` | MIT / Apache | **REUSE + EXTEND** | Anonymous EN/TH Web, News, Image, Video search + static HTML discovery + SSRF guard. |
| Anonymous JS Article Screenshots | `playwright 1.66.1` + host Chrome/Edge | Apache 2.0 | **REUSE** | Zero-cookie isolated screenshots reusing host browser (no duplicate Chromium download). |
| Public Video Range Download | `yt-dlp 2026.12.12` | Unlicense | **REUSE** | Bounded anonymous downloads (`--no-cookies --download-sections`). |
| CapCut & NLE Timeline Interop | `pyCapCut 0.0.4`, `OpenTimelineIO 0.18.1` | MIT / Apache 2.0 | **REUSE** | Non-destructive CapCut 10.x drafts (`AI_*`) + FCPXML / OTIO / EDL handoff. |
| Motion Graphics Engines | `Remotion 4.x`, `HyperFrames 0.10.x`, `Motion Canvas 3.17.x`, `Revideo 0.11.x` | MIT / Polyform | **REUSE + EXTEND** | Routed per task + shared `templates/motion/motionPrimitives.ts` primitives. |
| Contract Validation | `jsonschema 4.26.0` | MIT | **REUSE** | Validates all v2.0 JSON schemas (`schemas/v2_schemas.json`). |

## Optional Open-Source Tool Evaluation (Section 12 Audit)

| Candidate | Upstream | License | Windows / Venv Fit | Decision | Reason & Built-in Alternative |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **PySceneDetect** | `Breakthrough/PySceneDetect` | BSD-3 | Good (lightweight) | **OPTIONAL** | FFmpeg `select='gt(scene,0.28)'` already detects real scene cuts in `reference_analyzer.py` with zero added dependencies. |
| **OpenCV** | `opencv/opencv` | Apache 2.0 | ~90 MB wheel | **OPTIONAL** | `Pillow + numpy + scipy` already deliver sharpness, motion energy, color stats, and frame diffing faster with zero extra DLLs. |
| **librosa** | `librosa/librosa` | ISC | Installed (`1.0.1`) | **REUSE** | Active in `beat_sync.py`, `reference_analyzer.py`, and `sound_director.py`. |
| **OpenTimelineIO** | `AcademySoftwareFoundation/OpenTimelineIO` | Apache 2.0 | Installed (`0.18.1`) | **REUSE** | Active in `export_draft.py` (`--target nle`). |
| **whisperX** | `m-bain/whisperX` | BSD-2 | Conflicts with CPU-only `torch 2.16.0+cpu` & PyAV | **REJECTED** | `faster-whisper 1.2.1` already provides word-level CUDA timestamps cleanly without PyTorch CUDA wheel conflicts. |
| **open_clip** | `mlfoundations/open_clip` | MIT | Heavy (~1–4 GB weights, CPU-only torch) | **OPTIONAL / DEFERRED** | Kept optional; `media_library.py` uses fast lexical + visual quality + dHash + evidence-type evaluation by default. |
| **MediaPipe** | `google-ai-edge/mediapipe` | Apache 2.0 | Moderate (~80 MB, Python version sensitive) | **OPTIONAL / DEFERRED** | Safe-zone & framing guardrails handled deterministically; can be added optionally if automated face-box tracking is needed. |
| **SAM 2** | `facebookresearch/sam2` | Apache 2.0 | Very heavy (GPU VRAM >6 GB + CUDA torch) | **REJECTED FOR DEFAULT** | Incompatible with CPU-only `torch` and 4 GB RTX 3050 Ti VRAM budget. |
| **Demucs** | `facebookresearch/demucs` | MIT | Heavy (~800 MB weights, slow on CPU torch) | **OPTIONAL / DEFERRED** | Clean separate stems are exported natively during mixing via `master-audio --stems-dir`. |
| **PaddleOCR** | `PaddlePaddle/PaddleOCR` | Apache 2.0 | Heavy (~500 MB + paddlepaddle wheel) | **OPTIONAL / DEFERRED** | Subtitle integrity, Thai combining marks, overflow, and factual numbers are audited directly on SRT + visual contact sheets via `self_review.py` + `read_file`. |
| **Real-ESRGAN** | `xinntao/Real-ESRGAN` | BSD-3 | Heavy (GPU weights, outdated `basicsr` deps) | **REJECTED FOR DEFAULT** | Prefer selecting native high-resolution assets via `media-library evaluate` (rejecting `<360p`) over hallucinating upscaled details. |
| **Ollama** | `ollama/ollama` | MIT | External daemon (not installed) | **OPTIONAL** | Not required; Antigravity agent provides editorial reasoning directly while Python CLIs execute deterministic local analysis. |
| **gallery-dl** | `mikf/gallery-dl` | GPL-2.0 | Not installed | **SKIP** | Static HTML image discovery + `yt-dlp` already cover public articles and video sources. |
