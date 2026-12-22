---
name: media-research
description: Zero-API-key, no-login public media research, download, JS article screenshot, and bounded public video trimming (ddgs + requests/bs4 + Playwright host Chrome + yt-dlp + FFmpeg). Auto-triggers before scene assembly when a video edit has uncovered story beats, producing verified assets/scene_XX/ files, credits.json attribution, and media_plan.json.
---

# Public Media Research & Download (Zero-API-Key, Local)

Callable research and download capability integrated into the existing `video-studio` AI editing stack. The AI editor remains the creative decision-maker (story, timing, style, effects, audio).

## Runtime & Entry Point
- **Engine**: `%USERPROFILE%\.gemini\antigravity\scratch\video-studio\scripts\media_research.py`
- **Python venv**: `%USERPROFILE%\.gemini\antigravity\scratch\video-studio\.venv\Scripts\python.exe`
- **PATH Shim**: `media-research` (`%USERPROFILE%\.gemini\antigravity\scratch\video-studio\bin\media-research.cmd`)
- **Zero-duplicate dependencies**: `ddgs`, `requests` + `beautifulsoup4` + `lxml` + `Pillow` + `numpy`, `playwright` (driving host Chrome/Edge — no duplicate browser install), `yt-dlp`, `ffmpeg`/`ffprobe`.

## Auto-Trigger & Handoff Rule
Invoke automatically **after** analyzing the script/SRT/voice timing and local footage coverage, and **before** scene assembly — on any normal create or revision request (no extra keyword required):

1. **Skip with 0 external calls** when the user asks to skip research OR all story beats are already covered by supplied footage.
2. **Partial coverage**: research only uncovered beats.
3. **Revision**: pass `--changed-beats beat_id_1,beat_id_2` to preserve locked shots and reuse valid existing assets on unchanged beats.
4. **Never trigger recursively** on internal preview renders.

## Commands

```powershell
$py = "%USERPROFILE%\.gemini\antigravity\scratch\video-studio\.venv\Scripts\python.exe"
$mr = "%USERPROFILE%\.gemini\antigravity\scratch\video-studio\scripts\media_research.py"

# 1. Search (web | news | images | videos) — Thai or English
& $py $mr search --type images --query "AI data center server racks" --max 6
& $py $mr search --type news --query "AI technology news" --max 6 --region th-th
& $py $mr search --type videos --query "robotics automation factory" --max 6

# 2. Download verified image OR extract best figure/srcset/og:image from static article HTML
& $py $mr fetch-image --url "<image_or_article_url>" --out "assets\scene_01\001_subject.jpg"

# 3. Isolated anonymous JS-rendered article screenshot (host Chrome, zero cookies/login)
& $py $mr screenshot --url "<article_url>" --out "assets\scene_01\002_article.png"

# 4. Public video metadata probe + bounded range download + local FFmpeg trim (muted by default)
& $py $mr fetch-video --url "<public_video_url>" --out "assets\scene_02\003_action.mp4" --start 2 --end 6

# 5. Beat-level plan builder -> writes assets/scene_XX/*, credits.json, and media_plan.json
& $py $mr plan-build --request beat_request.json --project-dir "<project_dir>"
# Optional flags: --skip-research | --changed-beats beat_2
```

## Sourcing, Attribution & Safety Rules
- **Anonymous public access only**: zero API keys, zero logins, zero cookies, zero private tokens. Never send private scripts, subtitles, or local paths to external search engines — send minimal public query terms only.
- **No stock-license filtering**: do not filter or rank by license; **always** record attribution in `credits.json` with the original publisher/watch page `source_url` (never a temporary CDN link) and preserve any `rights_note` without claiming permission.
- **Automatic on-screen credit overlays remain OFF** (`"auto_credit_overlay": false`) unless the user explicitly enables them.
- **Respect blocks immediately**: never bypass login walls, paywalls, CAPTCHAs, Cloudflare challenges, or DRM. Move to the next accessible candidate or return structured `FALLBACK_LOCAL`.
- **SSRF & file validation**: every URL and redirect hop is checked against private/loopback IP ranges; files are verified via Pillow / `ffprobe` and deduplicated by SHA-256 + perceptual dHash.

## Placement & Output Schema
- Group SRT fragments into meaningful spoken ideas (do not force 1 asset per subtitle). Use 0 extra assets when existing footage/reaction carries the beat; 1 visual per clear idea; 2–3 only for distinct steps, contrasts, or evidence.
- Folder layout:
  - `assets/scene_01/001_<slug>.jpg`, `assets/scene_01/002_<slug>.png`, `assets/scene_02/003_<slug>.mp4`
  - `assets/scene_01/credits.json` (plus combined `assets/credits.json` index):
    ```json
    [
      {
        "file": "assets/scene_01/002_article.png",
        "media_type": "screenshot",
        "source_name": "<publisher>",
        "title": "<actual article headline>",
        "source_url": "https://example.org/original-article"
      }
    ]
    ```
  - `media_plan.json` at project root: `time_unit`, `fps`, `auto_credit_overlay`, `placements[]` (`sequence`, `scene_id`, `beat_id`, `asset_id`, `file`, `media_type`, `timeline_start`, `timeline_end`, `start_frame`, `end_frame`, `source_in`, `source_out`, `layer`, `crop_mode`, `placement_reason`, `credit_ref`, `status`, `locked`).
- Always inspect downloaded images / sampled video frames visually before handing approved local files to Remotion, HyperFrames, or FFmpeg scene assembly.
