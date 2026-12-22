# Editorial Intelligence, Anti-AI Slop 2.0 & Quality Rubric Reference

Progressive-disclosure reference guide for `ai-video-studio` v2.0.

## 1. Seven-Question Human Editorial Filter
Before keeping ANY visual element, motion, cutaway, or SFX on a beat, evaluate:
1. Does it improve viewer understanding?
2. Does it support the narrative progression?
3. Does it strengthen the intended emotion?
4. Does it direct visual attention cleanly?
5. Does it provide concrete, verifiable evidence?
6. Is it visually appropriate for the brand, platform, and subject?
7. Would an experienced human editor keep it?

If the answer is **No** across these questions, remove the element and let the original shot, speaker presence, or silence breathe.

## 2. Anti-AI Slop 2.0 Pattern Catalog (Avoid Unless Explicitly Justified)
- **Visual Clutter**: Floating rounded cards, fake SaaS/trading dashboards, fake terminal commands, decorative clicks, meaningless loading bars, generic glassmorphism, cheap neon glow, random gradient backgrounds, heavy drop shadows, decorative grids/HUDs, random tech particles, floating icons, excessive emoji, overused animated arrows.
- **Data & Media Abuse**: Fake charts, random numeric counters, repeated stock illustrations, unrelated stock footage, metaphorical footage presented as documentary proof.
- **Typography & Pacing Fatigue**: Full-screen text on every sentence, constant keyword highlighting, bouncing captions, identical scene durations, identical animation curves, repeated transition presets, constant camera zoom/shake, PowerPoint slide-flipping, Static Single-Frame Box Trap, duplicate headlines on the same frame.
- **Audio Slop**: Whoosh on every cut, impact hit on every keyword, typing sounds without typing, notification pings without UI, BGM overpowering narration, abrupt music cutoffs.

## 3. 100-Point Quality Scoring Rubric (`quality_score.json`)

| Category | Max | Assessment Type |
| :--- | :---: | :--- |
| Visual Composition | 15 | Objective + Creative Review |
| Storytelling | 15 | Creative Review *(marked unassessed until human/VLM review)* |
| Media Relevance | 15 | Candidate Evaluator + Creative Review |
| Typography | 10 | Objective (`SRT`/Thai checks) + Visual Review |
| Motion Quality | 10 | Objective (temporal/repetition) + Visual Review |
| Pacing | 10 | Objective (`beat_plan.json` variance) + Review |
| Sound Design | 10 | Objective (`loudnorm`/clipping/silence/density) |
| Human Editing Feel | 10 | Creative Review *(marked unassessed until review)* |
| Technical Quality | 5 | Objective (`ffprobe`, black/frozen frames, duration) |
| **Total** | **100** | **90–100: Delivery** · **80–89: Targeted Fix** · **<80: Redesign** |

**Critical Error Blockers (Always Block Delivery Regardless of Score):**
Missing media, corrupted output, missing required audio, audio clipping (`> -0.5 dBTP`), incorrect factual numbers, broken Thai combining marks, severe subtitle overflow, wrong duration beyond tolerance, black/dead-air frames, or Static-Box FAIL Gate.
