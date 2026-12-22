# Tool Audit & Compatibility Matrix

Reference evaluation matrix for zero-API-key, no-login local video editing & public media research on Windows 11 (`x64`, Python 3.12, Node.js 22+).

## Candidate Evaluation Matrix

| Capability | Tool / Version | Upstream Reference | Decision | Rationale |
| --- | --- | --- | --- | --- |
| Multi-Vertical Search (Web, News, Images, Videos) | `ddgs 9.16.1` (`primp`, `lxml`) | `https://github.com/deedy5/ddgs` | **INSTALL + ADAPT** | Anonymous search across Web (EN/TH), News, Images, Videos without extra daemons. Mapped `wt-wt -> us-en` for web queries to avoid `wt.wikipedia.org` DNS bug, plus anonymous `yt-dlp ytsearch` fallback if DDG video throttles. |
| JS-Rendered Article Screenshots | `playwright 1.66.1` (Python-only) + host Chrome/Edge | `https://github.com/microsoft/playwright` | **INSTALL + CONFIGURE** | Launches existing host Chrome/Edge in isolated zero-cookie anonymous context (`--no-first-run`), avoiding a ~200 MB duplicate browser download. |
| Browser MCP Server | Local Playwright in `media_research.py` | `https://github.com/microsoft/playwright-mcp` | **SKIP** | Direct Python Playwright is deterministic, isolated, and avoids extra MCP overhead. |
| Image Downloader MCP | `requests`, `beautifulsoup4`, `Pillow`, `numpy` | `https://github.com/cced3000/mcp-image-downloader` | **SKIP** | Upstream only fetches known URLs; local engine adds static HTML figure/`srcset`/`og:image` discovery, SSRF validation, Pillow verification, and SHA-256 + dHash deduplication. |
| Gallery Downloader | Static HTML + `yt-dlp` | `https://github.com/mikf/gallery-dl` | **SKIP** | Not needed for general articles, news, or standard public videos. |
| Public Video Range Download | `yt-dlp 2026.12.12` (WinGet / PATH) | `https://github.com/yt-dlp/yt-dlp` | **REUSE** | Direct anonymous CLI (`--no-cookies --download-sections`) handles YouTube, news channels, and Internet Archive. |
| Rust yt-dlp Wrapper MCP | `yt-dlp` direct CLI | `https://github.com/dinglebear-ai/rytdl` | **SKIP** | Would add a second download path and unrelated Plex/SSH/rclone features. |
| Video/Audio Processing & Mastering | `FFmpeg / FFprobe 9.1-full_build` | `https://github.com/FFmpeg/FFmpeg` | **REUSE** | Handles probing, even-dimension trimming, audio muting (`-an`), sidechain ducking, and two-pass `-14 LUFS` `loudnorm`. |
| Local Speech Transcription | `faster-whisper 1.2.1` (`large-v3-turbo`, CUDA/CPU) | `https://github.com/SYSTRAN/faster-whisper` | **REUSE** | Multilingual word-level timestamps; decodes audio via FFmpeg to avoid PyAV 17+ `metadata_errors` incompatibility. |
| Motion Graphics | `Remotion 4.x`, `HyperFrames 0.10.x`, `Manim` | `remotion.dev` / `heygen-com/hyperframes` | **REUSE** | Routed per task via `motion-graphics-router` and `media_plan.json`. |

## Verified Capabilities & Known Limitations
- **Verified LIVE**: EN/TH Web search, TH News search, Image search, Video search (+ `yt-dlp` fallback), static HTML article image extraction, direct image download, anonymous JS article screenshot, muted public video range trim (YouTube, BBC News, Internet Archive), SSRF private-IP blocking, 403 auto-fallback, `--skip-research` (`0` external calls), `--changed-beats` scoped revision (`REUSED` + locked shot preservation), `credits.json` & `media_plan.json` contract, and Remotion 60fps MP4 render + real-frame visual QC.
- **Known Limitations**:
  - Sites behind Cloudflare bot challenges, CAPTCHAs, login walls, paywalls, or DRM are skipped immediately (`BLOCKED_*`) — never bypassed.
  - Rate-limited hosts (e.g., Wikimedia returning HTTP 429 on rapid hits) are paused per `Retry-After` (`RATE_LIMITED`) while other sources continue.
