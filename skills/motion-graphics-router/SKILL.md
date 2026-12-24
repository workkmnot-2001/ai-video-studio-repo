---
name: motion-graphics-router
description: Professional Motion Graphics direction & local offline engine router (Remotion, HyperFrames, FFmpeg, Motion Canvas, Revideo, Manim, CapCut ProRes 4444 overlays) with reusable motion primitives, intentional easing, and Thai typography safety.
---

# Motion Graphics Router & Professional Motion Kit (v3.1)

All engines live isolated in `%USERPROFILE%\.gemini\antigravity\scratch\video-studio\`.
**PowerShell note**: Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or use `npm.cmd` / `npx.cmd`.

## Engine Selection Matrix (Reuse Before Adding Frameworks)

| Use Case | Best Engine | Directory |
| :--- | :--- | :--- |
| Fast cuts, logo/text overlays, fades, GPU encode (`h264_nvenc`), loudnorm | **FFmpeg Filtergraph** | CLI |
| Word-synced Reels/TikTok `9:16`, kinetic typography, data callouts, transparent CapCut `.mov` overlays | **Remotion** (`4.0.x`) | `remotion-app/` |
| Stylish HTML/CSS/GSAP web motion graphics, deterministic DOM/SVG MP4 | **HyperFrames** (`0.10.x`) | `hyperframes-app/` |
| Interactive vector/code explainers tuned in Vite editor | **Motion Canvas** (`3.17.x`) | `motion-canvas-app/` |
| Programmatic `renderVideo()` explainers, Rive animations | **Revideo** (`0.11.x`) | `revideo-app/` |
| Math, physics, formulas, animated vector plots (Python) | **Manim** | `manim-projects/` |
| Editable vertical talking-head + modular `.mov` overlay tracks | **CapCut Desktop** (`hybrid-creator-capcut`) | `export_draft.py` |

## Reusable Motion Primitives & Visual Compositing Rigs (V3.1)
Reuse shared motion & compositing primitives rather than rebuilding animations from scratch per project:
- **Curated Easing (`EASINGS`)**: `editorialOut`, `cinematicInOut`, `confidentSnap`, `gentleOvershoot` — never use default linear curves across all elements.
- **Cinematic 3D Camera (`Camera3D_V3.tsx`)**: Exact pinhole perspective, focal length control (`focalLengthMm`), automatic `lookAt` subject tracking, and shared optical Depth-of-Field (`focusZ`, `dofStrength`).
- **Grounded Visual Compositing (`GroundedSurfaceRig.tsx` + `visual_compositor.py`)**: Enforces ground-plane contact, dual-layer tire/base AO shadows, Fresnel surface reflections, horizon/perspective matching, and color-temperature integration in `photorealistic` mode (explicitly separate from `graphic_collage` / `intentional_surreal`). Never composite floating vehicles or products.
- **Grapheme-Aware Thai Reveal (`GraphemeAwareThai.tsx`)**: Uses `Intl.Segmenter("th", { granularity: "word" })` to animate intact Thai words without baseline `overflow: hidden` slicing or mid-character `clipPath` so isolated Thai vowels/tone marks (`่ ้ ๊ ๋ ิ ี ึ ื ุ ู`) NEVER detach during motion.
- **Hardware 3D PBR Product Engine (`moderngl`)**: For physical 3D product inertia (`M23`), prefer real 3D geometry & OpenGL PBR shading (`render_m23_3d_camera.py`) over faking impossible rotation on flat 2D images.
- **Approved Motion Behaviors (`style_memory.json` — Collection 1 Complete: 8/8)**: `M01` (Push-In), `M03` (Parallax behavior ONLY — photorealistic vehicle compositing requires `visual_compositor.py` PASS), `M05` (Zero-Seam Mask Reveal v3.1), `M09` (Grapheme-Aware Kinetic Typography v3.1), `M11` (Typography Occlusion), `M13` (Media Wall Expansion), `M16` (Massive Scale Reveal), `M23` (True 3D PBR Physical Inertia v3.1).
- **Zero-Seam Physical Mask Transitions**: When concealing a scene cut behind a passing foreground object (`M05`), verify mathematically & frame-by-frame that the passing object covers 100% of frame height (`y = 0..1920`) across the entire mask reveal window with zero seam beneath or above.

## Professional Motion Design Principles
- **Purposeful Movement Only**: Choose motion from narrative intent, speech emphasis, subject importance, and continuity with the previous/following shot.
- **Intentional Holds & Settling**: Include anticipation, deceleration, settling, and holds — do not force continuous motion or artificial 3D depth when source footage cannot support it.
- **CapCut Editable Boundary**: When the user wants editable CapCut handoff, export individual animated elements as transparent `1080×1920`, `60 fps` ProRes 4444 `.mov` (`--codec=prores --prores-profile=4444 --image-format=png --pixel-format=yuva444p10le`) — never silently bake editable overlays into a flat single video.

## Quick Commands
- **Remotion**: `npm.cmd run studio` | `npm.cmd run render` | `npm.cmd run render:alpha`
- **HyperFrames**: `npm.cmd run doctor` | `npm.cmd run preview` | `npm.cmd run render`
- **Motion Canvas / Revideo**: `npm.cmd start` | `npm.cmd run render`
- **Manim**: `& '%USERPROFILE%\.gemini\antigravity\scratch\video-studio\.venv\Scripts\manim.exe' -qh -t scene.py SceneClass`
- **Media Handoff**: Read `media_plan.json` and `storyboard.json` before assembly; keep `auto_credit_overlay: false` by default.
- **Thai Font Safety**: `LINE Seed Sans TH`, `IBM Plex Sans Thai`, `Prompt`, `Anuphan`, `Tahoma`, `Leelawadee UI`.
