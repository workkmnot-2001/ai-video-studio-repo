---
name: motion-graphics-router
description: Guide for selecting and running the right local offline Motion Graphics engine (FFmpeg, Remotion, HyperFrames, Motion Canvas, Revideo, Manim) inside video-studio, including transparent alpha overlay export for CapCut Desktop drafts.
---

# Motion Graphics Router (`video-studio`)

All engines live isolated in `%USERPROFILE%\.gemini\antigravity\scratch\video-studio\`.
**PowerShell note**: Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once to use `npm` / `npx` directly, or fall back to `npm.cmd` / `npx.cmd`.

## Engine Selection Matrix

| Use Case | Best Engine | Directory |
| :--- | :--- | :--- |
| Simple logo/text overlay, fade, concat, fast GPU encode (`h264_nvenc`) | **FFmpeg Filtergraph** | CLI |
| Talking-head captions (word highlight), Reels/TikTok 9:16, infographics, product demos | **Remotion** (`4.0.551`) | `remotion-app/` |
| Stylish HTML/CSS/GSAP web motion graphics, deterministic MP4 from DOM/SVG | **HyperFrames** (`0.10.58`) | `hyperframes-app/` |
| Hand-crafted technical/code explainers tuned interactively in Vite editor | **Motion Canvas** (`3.17.2`) | `motion-canvas-app/` |
| Automated/scripted backend explainers (`renderVideo()` API), Rive animations | **Revideo** (`0.11.0`) | `revideo-app/` |
| Math, physics, formulas, vector diagrams, animated plots (Python) | **Manim** | `manim-projects/` |

*(See dedicated installed skills for deep API guidance: `remotion-best-practices`, `remotion-captions`, `remotion-render`, `hyperframes`, `hyperframes-cli`, `earshot`, `ffmpeg-audio-cut`.)*

## Quick Commands

### Remotion (`remotion-app/`)
- Preview: `npm.cmd run studio`
- Render MP4: `npm.cmd run render`
- Render transparent overlay for CapCut (`ProRes 4444 .mov`): `npm.cmd run render:alpha`

### HyperFrames (`hyperframes-app/`)
- Diagnostics: `npm.cmd run doctor`
- Preview: `npm.cmd run preview`
- Render MP4: `npm.cmd run render`

### Motion Canvas (`motion-canvas-app/`)
- Interactive Vite editor: `npm.cmd start`

### Revideo (`revideo-app/`)
- Preview: `npm.cmd start`
- Render: `npm.cmd run render`

### Manim (`manim-projects/`)
- Fast preview render:
  ```powershell
  & '%USERPROFILE%\.gemini\antigravity\scratch\video-studio\.venv\Scripts\manim.exe' -ql manim-projects\demo_scene.py DemoThaiScene
  ```
- Transparent overlay for CapCut (`-t` flag):
  ```powershell
  & '%USERPROFILE%\.gemini\antigravity\scratch\video-studio\.venv\Scripts\manim.exe' -qh -t manim-projects\demo_scene.py DemoThaiScene
  ```
- Note: Standard `Text(..., font="Tahoma")` works without LaTeX; MiKTeX is only required if using `MathTex`.

## Public Media Research Handoff (Before Scene Assembly)
- Before assembling scenes in **Remotion**, **HyperFrames**, **Motion Canvas**, or **Revideo**, check beat-level visual coverage against the script/SRT.
- If any beat needs real public imagery, article/news screenshots, or muted public video B-roll (and the user did not supply footage or request skip), run the global **`media-research`** skill (`scripts\media_research.py` / `media-research` CLI) once before rendering.
- Read `media_plan.json` (converting `timeline_start`/`timeline_end` once to composition `fps` via `start_frame`/`end_frame`) and stage approved `assets/scene_XX/*` files into the active scene builder (`public/assets/...` for Remotion/HyperFrames), preserving `credits.json` attribution (automatic on-screen credits OFF by default).

## Thai Font Safety
Embed or specify verified Thai fonts (`LINE Seed Sans TH`, `IBM Plex Sans Thai`, `Prompt`, `Anuphan`, `Tahoma`, `Leelawadee UI`) with generous vertical padding (`paddingTop >= 20px`) inside masked containers so Thai vowels and stacked tone marks (`ั่`, `ี่`, `ึ`) never clip or render as missing-glyph boxes (`□□□`).
