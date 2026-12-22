---
name: motion-graphics-router
description: Professional Motion Graphics direction & local offline engine router (Remotion, HyperFrames, FFmpeg, Motion Canvas, Revideo, Manim, CapCut ProRes 4444 overlays) with reusable motion primitives, intentional easing, and Thai typography safety.
---

# Motion Graphics Router & Professional Motion Kit (v2.0)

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

## Reusable Motion Primitives (`templates/motion/motionPrimitives.ts`)
Reuse shared motion primitives rather than rebuilding animations from scratch per project:
- **Curated Easing (`EASINGS`)**: `editorialOut`, `cinematicInOut`, `confidentSnap`, `gentleOvershoot` — never use default linear curves across all elements.
- **Camera Rig (`computeCameraTransform`)**: `hold`, `slow_push_in`, `punch_in`, `controlled_zoom_out`, `pan_left`, `pan_right`, `dolly_25d` — deterministic, eased, zero shaky jitter.
- **Thai-Safe Kinetic Mask Reveal (`computeMaskReveal`)**: Enforces `paddingTop >= 24px` inside overflow masks so Thai tone marks (`ั่`, `ี่`, `ึ`) never clip.
- **Staggered Reveals (`staggeredProgress`)**: Offsets sibling elements cleanly so objects never pop simultaneously on frame 0.
- **Zero-Dead-Air Wipes (`computeWipeClipPath`)**: Overlapping clip-path wipes so no black transition frame ever appears.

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
