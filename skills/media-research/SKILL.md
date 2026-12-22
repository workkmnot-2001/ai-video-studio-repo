---
name: media-research
description: Zero-API-key, no-login Smart Public Media Research, candidate relevance/quality evaluator, local media library, JS article screenshot, and bounded public video trimming (ddgs + requests/bs4 + Playwright host Chrome + yt-dlp + FFmpeg). Auto-triggers before scene assembly for uncovered story beats, producing verified assets/scene_XX/ files, credits.json attribution, and media_plan.json.
---

# Smart Public Media Research & Local Library (v2.0, Zero-API-Key)

Callable semantic sourcing, candidate scoring, and persistent local media library integrated into `ai-video-studio`. Search local project files and the local media library **before** making external web requests.

## Runtime & Entry Points
- **Web/Video Research CLI**: `media-research` (`%USERPROFILE%\.gemini\antigravity\scratch\video-studio\scripts\media_research.py`)
- **Smart Evaluator & Local Library CLI**: `media-library` (`%USERPROFILE%\.gemini\antigravity\scratch\video-studio\scripts\media_library.py`)
- **Private Local Library Storage (Outside Repo)**: `%USERPROFILE%\.gemini\antigravity\scratch\video-studio\media_library\`
- **Zero-duplicate dependencies**: `ddgs`, `requests`, `beautifulsoup4`, `lxml`, `Pillow`, `numpy`, `playwright` (host Chrome/Edge), `yt-dlp`, `ffmpeg`/`ffprobe`.

## Auto-Trigger & Sourcing Priority
1. **Local project assets first**: Inspect supplied footage/images before searching externally.
2. **Local Media Library second**: Query `media-library index-search --query "<terms>"` to reuse verified local assets without redundant downloads.
3. **Public search third** *(only for remaining uncovered beats)*: Generate precise Thai + English queries from beat meaning, entities, locations, events, and dates.
4. **Skip with 0 external calls** when the user skips research or all beats are covered (`--skip-research`). On revisions, pass `--changed-beats beat_1,beat_2` to preserve locked shots.

## Evidence Classification & Candidate Evaluation
Distinguish evidence types cleanly: `literal_supporting`, `contextual_broll`, `documentary_evidence`, `historical_footage`, `illustrative_footage`, `metaphorical_footage`, `background_texture`, `actual_screenshot`, `data_visualization`.
- **Hard Rule**: Never accept `metaphorical_footage` as `documentary_evidence`, `historical_footage`, `actual_screenshot`, or `data_visualization`.
- **Fallback Hierarchy** when no suitable candidate passes evaluation: (1) original user footage → (2) authorized project assets → (3) primary-source material → (4) licensed media → (5) purpose-built factual typography/diagram → (6) clean continuation of original shot. Never fabricate news, quotes, logos, or financial data.

## Commands

```powershell
# 1. Search local media library first
media-library index-search --query "office rental bangkok interior" --limit 5

# 2. Public search (web | news | images | videos) — Thai or English
media-research search --type images --query "modern bangkok office interior" --max 6
media-research search --type news --query "ข่าวเทคโนโลยี AI ล่าสุด" --max 6 --region th-th
media-research search --type videos --query "robotics automation factory" --max 6

# 3. Fetch image / anonymous JS screenshot / bounded muted public video
media-research fetch-image --url "<url>" --out "assets\scene_01\001_subject.jpg"
media-research screenshot --url "<article_url>" --out "assets\scene_01\002_article.png"
media-research fetch-video --url "<video_url>" --out "assets\scene_02\003_action.mp4" --start 2 --end 6

# 4. Evaluate candidate relevance, sharpness, aspect fit, watermark risk & evidence match
media-library evaluate --file "assets\scene_01\001_subject.jpg" --query "modern bangkok office" --required-evidence literal_supporting --candidate-evidence literal_supporting --aspect 9:16

# 5. Index verified asset into persistent local library (deduplicated via SHA-256 + dHash)
media-library index-add --file "assets\scene_01\001_subject.jpg" --tags "office,bangkok,interior" --source-url "https://example.org/article" --project "my_project"

# 6. Beat-level plan builder -> assets/scene_XX/*, credits.json, media_plan.json
media-research plan-build --request beat_request.json --project-dir "<project_dir>"
# Revision flags: --skip-research | --changed-beats beat_2
```

## Safety & Attribution Rules
- Strictly anonymous: zero API keys, zero logins, zero cookies; never send private scripts or local paths to external search engines.
- Always record original publisher/watch page `source_url` in `credits.json` (never temporary CDN URLs); leave `"auto_credit_overlay": false` unless explicitly requested.
- Immediately skip login walls, paywalls, CAPTCHAs, Cloudflare challenges, or DRM (`BLOCKED_*`) — never bypass.
- SSRF guard blocks private/loopback IP redirects; visually inspect every accepted image/frame before scene assembly.
