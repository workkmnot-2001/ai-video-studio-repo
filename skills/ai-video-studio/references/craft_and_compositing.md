# Core Craft, Anti-AI Slop 2.0, Visual Compositing V3.1 & Thai Rules

On-demand reference for `/ai-video-studio`. Load when planning visuals, creating motion graphics, compositing, handling Thai captions, or running visual QC.

---

## Core Craft Principles (Meaning Before Motion, Anti-AI Slop 2.0)
- **Design first, code second**: Understand core message, audience, platform, speaker energy, and factual numbers before creating graphics.
- **Human Editorial Restraint**: Before adding any graphic, effect, or cutaway, ask if it improves understanding, supports narrative, strengthens emotion, directs attention, or provides real evidence. Keeping original speaker footage, clean hard cuts, holds, and silence is often stronger than adding graphics.
- **Anti-AI Slop 2.0 Guardrails**:
  - Avoid unjustified floating rounded cards, fake dashboards/terminals, decorative clicks, generic glassmorphism, cheap neon glow, random particles/HUDs, overused arrows, constant camera zoom/shake, whoosh-on-every-cut, identical scene durations, repeated layouts/transitions, and full-screen text on every sentence (allow only when explicitly justified by brief/brand/reference).
  - **No Static Single-Frame Box Trap**: Never lock the whole video inside one frozen outer frame/skin (>50% of screen) swapping only an inner box. Use multi-angle cinematography (Macro → Full-screen Zoom-Through → Angle Cut → Pull-back).
  - **No Fake Flat-CSS Photorealistic 3D/Hardware**: Use real assets, clean editorial vector craft, or actual 3D renders instead of flat CSS box-shadow skins.
  - **No Hard-Cut Slide-Flipping & Zero Duplicate Copy**: Use purposeful motion/overlaps for screen changes and never repeat identical headline/CTA copy in two zones of the same frame.
  - **Factual Integrity**: Never fabricate real-world footage, statistics, news, quotes, logos, or financial figures; never use metaphorical footage as documentary evidence.

---

## Visual Compositing Intelligence & Anti-Slop Validation (V3.1)
Before compositing any foreground object/subject/vehicle/product onto a background in `photorealistic` mode, evaluate all 7 physical reality questions:
1. Where is the object located?
2. What supports it?
3. Where is the light coming from?
4. Does it belong here?
5. Does its perspective/camera elevation match the horizon?
6. Does it cast an appropriate contact shadow + AO + surface reflection?
7. Does it remain grounded throughout the entire animation?

- **Pre-Render Validation Command**:
  ```powershell
  visual-compositor validate --fg "<fg.png>" --bg "<bg.jpg>" --subject-type "<type>" --mode photorealistic
  ```
  *(Or run via `%USERPROFILE%\.gemini\antigravity\scratch\video-studio\scripts\visual_compositor.py`)*
  If incompatible (e.g., high-angle car over water with no road), **replace the asset or switch layout — never force unrealistic floating composites**.
- **Compositing Mode Distinction**: Explicitly distinguish `photorealistic` compositing from `graphic_collage` and `intentional_surreal` art direction so abstract graphic designs are never falsely penalized.
- **Mandatory Anti-Slop Visual Rejections**:
  - Floating vehicles/products
  - Incorrect scale or incompatible perspective
  - Missing contact shadows
  - Inconsistent lighting/color temperature
  - Visible cutout boxes/halos
  - Incorrect depth ordering or unmotivated placement
  - Broken Thai typography (isolated floating vowels/tone marks)
  - Visible transition seams beneath/above foreground wipes

---

## Thai Language Optimization (Grapheme-Aware V3.1)
- Protect Thai vowels/tone marks (`paddingTop >= 24px`, zero orphaned combining marks, no unsupported glyphs like `→`/`⚠` in `LINE Seed Sans TH App`).
- Natural 1-line ~4–5 word phrase breaks on `9:16`, locked safe position, zero face obstruction.
- **NEVER animate Thai reveals using `overflow: hidden` baseline slicing or mid-word horizontal `clipPath`** (which detach floating vowels/tone marks like `่ ้ ๊ ๋ ิ ี ึ ื ุ ู`).
- Always use whole-word / grapheme-cluster animation (`Intl.Segmenter("th", { granularity: "word" })` via `GraphemeAwareThai.tsx`).

---

## Approved Reusable Motion Behaviors
Stored in `style_memory.json` → `motion_behavior` (**Collection 1 Complete: 8/8 Approved**, decoupled from assets/style/layout):
- `M01` **Cinematic Push-In** *(Approved v3.0)*
- `M03` **Multi-Layer Parallax** *(Approved v3.0 — motion behavior ONLY; photorealistic vehicle/product compositing requires `visual_compositor.py` PASS)*
- `M05` **Motivated Mask Reveal** *(Approved v3.1 — zero-seam 100% silhouette coverage)*
- `M09` **Impact Kinetic Typography** *(Approved v3.1 — grapheme-aware whole-word Thai reveal)*
- `M11` **Typography Occlusion** *(Approved v3.0)*
- `M13` **Media Wall Expansion** *(Approved v3.0)*
- `M16` **Massive Scale Reveal** *(Approved v3.0)*
- `M23` **Physical Inertia** *(Approved v3.1 — true 3D ModernGL PBR rigid-body inertia)*
