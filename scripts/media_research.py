#!/usr/bin/env python3
"""Zero-API-key, no-login Public Media Research & Download engine for video-studio.

Capabilities:
  1. search      : Web, news, image, and video search via ddgs (Thai + English)
  2. fetch-image : Static HTML figure/srcset/og:image discovery & verified image download
  3. screenshot  : Isolated anonymous JS-rendered article capture via host Chrome + Playwright
  4. fetch-video : Public video metadata check, range download via yt-dlp, FFmpeg trim & mute
  5. plan-build  : Beat-level media sourcing, revision-safe reuse, credits.json & media_plan.json

Safety & policy guarantees:
  - Strictly anonymous public access: zero API keys, zero logins, zero cookies.
  - No stock-license filtering; always preserves publisher attribution & rights notes.
  - SSRF guard validates every public HTTP(S) URL and redirect hop (blocks private/loopback IPs).
  - Immediately skips login walls, paywalls, CAPTCHAs, Cloudflare challenges, and DRM.
  - Per-host rate pacing, Retry-After handling, SHA-256 + perceptual dHash deduplication.
"""
from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import numpy as np
import requests
from bs4 import BeautifulSoup
from PIL import Image

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/134.0.0.0 Safari/537.36"
)

MAX_IMAGE_BYTES = 18 * 1024 * 1024
MAX_HTML_BYTES = 4 * 1024 * 1024
MIN_IMAGE_DIM = 300
HTTP_TIMEOUT = 18
HOST_MIN_GAP_S = 0.85

BLOCK_HTML_MARKERS = (
    "attention required! | cloudflare",
    "just a moment...",
    "cf-browser-verification",
    "checking your browser before accessing",
    "verify you are human",
    "g-recaptcha",
    "h-captcha",
    "cf-turnstile",
    "please enable cookies",
    "subscribe to continue reading",
    "already a subscriber? sign in",
    "create a free account to continue",
)

BAD_IMAGE_PATTERNS = (
    "sprite", "favicon", "logo", "icon", "avatar", "badge", "pixel",
    "tracking", "analytics", "doubleclick", "googlesyndication", "adservice",
    "1x1", "spacer", "blank.gif", "placeholder",
)

BROWSER_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    str(
        Path.home()
        / ".cache"
        / "hyperframes"
        / "chrome"
        / "chrome-headless-shell"
        / "win64-158.0.8127.107"
        / "chrome-headless-shell-win64"
        / "chrome-headless-shell.exe"
    ),
]

_HOST_LAST_HIT: dict[str, float] = {}
_RATE_LIMITED_HOSTS: dict[str, float] = {}


class MediaBlockedError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def sanitize_slug(text: str, max_len: int = 36) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", text.strip().lower()).strip("_")
    if not cleaned:
        cleaned = "asset"
    return cleaned[:max_len].strip("_") or "asset"


def validate_public_url(url: str) -> str:
    """Validate http(s) scheme and ensure DNS resolves only to public global IPs (SSRF guard)."""
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https"):
        raise MediaBlockedError("INVALID_SCHEME", f"Unsupported URL scheme: {parsed.scheme}")
    host = parsed.hostname
    if not host:
        raise MediaBlockedError("INVALID_HOST", "Missing hostname in URL")
    if host.lower() in ("localhost", "localhost.localdomain"):
        raise MediaBlockedError("PRIVATE_TARGET", f"Blocked local hostname: {host}")

    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), proto=socket.IPPROTO_TCP)
    except socket.gaierror as exc:
        raise MediaBlockedError("DNS_FAILED", f"DNS lookup failed for {host}: {exc}") from exc

    if not infos:
        raise MediaBlockedError("DNS_EMPTY", f"No IP addresses resolved for {host}")

    for info in infos:
        ip_str = info[4][0]
        ip_obj = ipaddress.ip_address(ip_str)
        if (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_multicast
            or ip_obj.is_reserved
            or ip_obj.is_unspecified
        ):
            raise MediaBlockedError("PRIVATE_TARGET", f"Blocked non-public IP {ip_str} for {host}")
    return url.strip()


def _pace_host(host: str) -> None:
    now = time.monotonic()
    paused_until = _RATE_LIMITED_HOSTS.get(host, 0.0)
    if paused_until > now:
        raise MediaBlockedError("RATE_LIMITED", f"Host {host} paused due to rate limiting")
    last = _HOST_LAST_HIT.get(host, 0.0)
    wait = HOST_MIN_GAP_S - (now - last)
    if wait > 0:
        time.sleep(wait)
    _HOST_LAST_HIT[host] = time.monotonic()


def safe_http_get(url: str, max_bytes: int, accept: str = "*/*") -> tuple[requests.Response, bytes, str]:
    """Perform anonymous GET with hop-by-hop SSRF validation, rate pacing, and block detection."""
    current = validate_public_url(url)
    session = requests.Session()
    session.trust_env = False  # never inherit proxy auth or hidden credentials

    for _ in range(6):
        host = (urlparse(current).hostname or "").lower()
        _pace_host(host)
        resp = session.get(
            current,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": accept,
                "Accept-Language": "th-TH,th;q=0.9,en-US;q=0.8,en;q=0.7",
                "DNT": "1",
            },
            timeout=HTTP_TIMEOUT,
            allow_redirects=False,
            stream=True,
        )
        if resp.status_code in (301, 302, 303, 307, 308):
            loc = resp.headers.get("Location")
            resp.close()
            if not loc:
                raise MediaBlockedError("BAD_REDIRECT", f"Redirect without Location from {current}")
            current = validate_public_url(urljoin(current, loc))
            continue

        if resp.status_code == 429:
            retry_after = resp.headers.get("Retry-After", "60")
            try:
                delay = min(300.0, max(10.0, float(retry_after)))
            except ValueError:
                delay = 60.0
            _RATE_LIMITED_HOSTS[host] = time.monotonic() + delay
            resp.close()
            raise MediaBlockedError("RATE_LIMITED", f"HTTP 429 from {host} (Retry-After={retry_after})")

        if resp.status_code in (401, 402, 403):
            cf = resp.headers.get("cf-mitigated", "")
            resp.close()
            code = "BLOCKED_CAPTCHA" if cf else ("BLOCKED_PAYWALL" if resp.status_code == 402 else "BLOCKED_ACCESS")
            raise MediaBlockedError(code, f"HTTP {resp.status_code} from {host}")

        if resp.status_code >= 400:
            code_num = resp.status_code
            resp.close()
            raise MediaBlockedError("HTTP_ERROR", f"HTTP {code_num} from {current}")

        chunks: list[bytes] = []
        total = 0
        for chunk in resp.iter_content(chunk_size=65536):
            if not chunk:
                continue
            total += len(chunk)
            if total > max_bytes:
                resp.close()
                raise MediaBlockedError("SIZE_LIMIT", f"Response exceeded {max_bytes} bytes: {current}")
            chunks.append(chunk)
        body = b"".join(chunks)
        resp.close()
        return resp, body, current

    raise MediaBlockedError("TOO_MANY_REDIRECTS", f"Exceeded redirect limit for {url}")


def detect_html_block(html_text: str) -> str | None:
    lower = html_text[:60000].lower()
    for marker in BLOCK_HTML_MARKERS:
        if marker in lower:
            if "cloudflare" in marker or "captcha" in marker or "turnstile" in marker or "human" in marker:
                return "BLOCKED_CAPTCHA"
            if "subscribe" in marker or "account" in marker:
                return "BLOCKED_PAYWALL"
            return "BLOCKED_ACCESS"
    return None


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_dhash(path: Path) -> str:
    """Compute 64-bit perceptual difference hash via Pillow + NumPy (no extra package)."""
    with Image.open(path) as img:
        gray = img.convert("L").resize((9, 8), Image.Resampling.BILINEAR)
        arr = np.asarray(gray, dtype=np.int16)
        diff = arr[:, 1:] > arr[:, :-1]
        bits = "".join("1" if b else "0" for b in diff.flatten())
        return f"{int(bits, 2):016x}"


def hamming_hex(h1: str, h2: str) -> int:
    return (int(h1, 16) ^ int(h2, 16)).bit_count()


def inspect_image_file(path: Path) -> dict[str, Any]:
    with Image.open(path) as img:
        img.verify()
    with Image.open(path) as img:
        w, h = img.size
        fmt = (img.format or "JPEG").upper()
    return {
        "width": w,
        "height": h,
        "format": fmt,
        "bytes": path.stat().st_size,
        "sha256": compute_sha256(path),
        "dhash": compute_dhash(path),
    }


def run_ddgs_search(search_type: str, query: str, max_results: int = 8, region: str = "us-en") -> dict[str, Any]:
    from ddgs import DDGS

    ddgs = DDGS()
    raw: list[dict[str, Any]] = []
    # ddgs 9.16.x derives Wikipedia subdomain from region prefix; 'wt-wt' causes DNS error on wt.wikipedia.org
    eff_region = "us-en" if (search_type == "web" and region == "wt-wt") else region
    if search_type == "web":
        last_exc: Exception | None = None
        for backend in ("auto", "bing", "yahoo"):
            try:
                raw = list(ddgs.text(query, region=eff_region, backend=backend, max_results=max_results) or [])
                if raw:
                    break
            except Exception as exc:
                last_exc = exc
        if not raw and last_exc is not None:
            raise last_exc
    elif search_type == "news":
        raw = list(ddgs.news(query, region=region, max_results=max_results) or [])
    elif search_type == "images":
        raw = list(ddgs.images(query, region=region, max_results=max_results) or [])
    elif search_type == "videos":
        try:
            raw = list(ddgs.videos(query, region=region, max_results=max_results) or [])
        except Exception:
            raw = []
        if not raw:
            # Anonymous fallback via existing yt-dlp ytsearch (no extra dependencies)
            ytp = subprocess.run(
                ["yt-dlp", "--no-cookies", "--flat-playlist", "--dump-json", f"ytsearch{max_results}:{query}"],
                capture_output=True, text=True, timeout=30,
            )
            if ytp.returncode == 0:
                for line in ytp.stdout.splitlines():
                    if not line.strip():
                        continue
                    try:
                        obj = json.loads(line)
                        raw.append({
                            "title": obj.get("title", ""),
                            "url": obj.get("url") or obj.get("webpage_url", ""),
                            "duration": str(obj.get("duration") or ""),
                            "publisher": obj.get("uploader") or obj.get("channel") or "YouTube",
                            "published": obj.get("upload_date", ""),
                            "description": (obj.get("description") or "")[:200],
                        })
                    except Exception:
                        continue
    else:
        raise ValueError(f"Unsupported search_type: {search_type}")

    normalized: list[dict[str, Any]] = []
    for item in raw:
        if search_type == "web":
            normalized.append({
                "title": item.get("title", ""),
                "url": item.get("href") or item.get("url", ""),
                "snippet": item.get("body", ""),
                "source_name": urlparse(item.get("href") or item.get("url", "")).netloc,
            })
        elif search_type == "news":
            u = item.get("url") or item.get("href", "")
            normalized.append({
                "title": item.get("title", ""),
                "url": u,
                "date": item.get("date", ""),
                "source_name": item.get("source") or urlparse(u).netloc,
                "image_url": item.get("image", ""),
                "snippet": item.get("body", ""),
            })
        elif search_type == "images":
            page_u = item.get("url", "")
            img_u = item.get("image", "")
            normalized.append({
                "title": item.get("title", ""),
                "image_url": img_u,
                "source_url": page_u or img_u,
                "source_name": item.get("source") or urlparse(page_u or img_u).netloc,
                "width": item.get("width"),
                "height": item.get("height"),
            })
        elif search_type == "videos":
            u = item.get("content") or item.get("url") or item.get("embed_url", "")
            normalized.append({
                "title": item.get("title", ""),
                "url": u,
                "duration": item.get("duration", ""),
                "source_name": item.get("publisher") or item.get("uploader") or urlparse(u).netloc,
                "date": item.get("published", ""),
                "snippet": item.get("description", ""),
            })

    return {
        "ok": True,
        "search_type": search_type,
        "query": query,
        "region": region,
        "count": len(normalized),
        "results": normalized,
    }


def _pick_largest_from_srcset(srcset: str, base_url: str) -> str | None:
    best_url = None
    best_score = -1.0
    for part in srcset.split(","):
        tokens = part.strip().split()
        if not tokens:
            continue
        cand = urljoin(base_url, tokens[0])
        score = 1.0
        if len(tokens) > 1:
            m = re.match(r"(\d+(?:\.\d+)?)(w|x)", tokens[1].lower())
            if m:
                val = float(m.group(1))
                score = val if m.group(2) == "w" else val * 1000.0
        if score > best_score:
            best_score = score
            best_url = cand
    return best_url


def extract_static_article_media(article_url: str) -> dict[str, Any]:
    """Inspect static HTML, article figures, srcset, lazy-loaded images & publisher metadata."""
    resp, body, final_url = safe_http_get(article_url, max_bytes=MAX_HTML_BYTES, accept="text/html,application/xhtml+xml")
    html_text = body.decode(resp.encoding or "utf-8", errors="replace")
    blocked = detect_html_block(html_text)
    if blocked:
        raise MediaBlockedError(blocked, f"Page blocked ({blocked}): {final_url}")

    soup = BeautifulSoup(html_text, "lxml")
    meta_title = (
        (soup.find("meta", property="og:title") or {}).get("content")
        or (soup.find("meta", attrs={"name": "twitter:title"}) or {}).get("content")
        or (soup.title.string.strip() if soup.title and soup.title.string else "")
    )
    meta_site = (
        (soup.find("meta", property="og:site_name") or {}).get("content")
        or urlparse(final_url).netloc
    )
    meta_date = (
        (soup.find("meta", property="article:published_time") or {}).get("content")
        or (soup.find("meta", attrs={"name": "pubdate"}) or {}).get("content")
        or ""
    )
    rights_note = (
        (soup.find("meta", attrs={"name": "copyright"}) or {}).get("content")
        or (soup.find("meta", attrs={"name": "rights"}) or {}).get("content")
        or ""
    )

    candidates: list[dict[str, Any]] = []
    seen_urls: set[str] = set()

    def push_cand(u: str | None, priority: int, alt: str = "") -> None:
        if not u:
            return
        full = urljoin(final_url, u.strip())
        if not full.startswith(("http://", "https://")) or full in seen_urls:
            return
        low = full.lower()
        if any(b in low for b in BAD_IMAGE_PATTERNS) or low.endswith(".svg"):
            return
        seen_urls.add(full)
        candidates.append({"url": full, "priority": priority, "alt": alt.strip()})

    # 1. Article / figure / picture / srcset / lazy-loaded images first (highest editorial relevance)
    scope = soup.find("article") or soup.find("main") or soup.body or soup
    for fig in scope.find_all(["figure", "picture"]):
        for src in fig.find_all("source"):
            ss = src.get("srcset") or src.get("data-srcset")
            if ss:
                push_cand(_pick_largest_from_srcset(ss, final_url), 10)
        for img in fig.find_all("img"):
            ss = img.get("srcset") or img.get("data-srcset")
            if ss:
                push_cand(_pick_largest_from_srcset(ss, final_url), 10, img.get("alt") or "")
            for attr in ("data-original", "data-src", "data-lazy-src", "src"):
                if img.get(attr):
                    push_cand(img.get(attr), 9, img.get("alt") or "")

    # 2. Publisher OpenGraph / Twitter hero images
    for prop in ("og:image", "og:image:secure_url"):
        tag = soup.find("meta", property=prop)
        if tag and tag.get("content"):
            push_cand(tag["content"], 8, meta_title)
    tw = soup.find("meta", attrs={"name": "twitter:image"})
    if tw and tw.get("content"):
        push_cand(tw["content"], 7, meta_title)

    # 3. Remaining images inside article scope
    for img in scope.find_all("img"):
        ss = img.get("srcset") or img.get("data-srcset")
        if ss:
            push_cand(_pick_largest_from_srcset(ss, final_url), 6, img.get("alt") or "")
        for attr in ("data-original", "data-src", "src"):
            if img.get(attr):
                push_cand(img.get(attr), 5, img.get("alt") or "")

    candidates.sort(key=lambda c: c["priority"], reverse=True)
    return {
        "source_url": final_url,
        "source_name": meta_site.strip(),
        "title": meta_title.strip(),
        "published_date": meta_date.strip(),
        "rights_note": rights_note.strip(),
        "candidates": candidates[:12],
    }


def download_and_verify_image(
    url: str,
    out_path: Path,
    source_url: str | None = None,
    source_name: str | None = None,
    title: str | None = None,
    min_dim: int = MIN_IMAGE_DIM,
) -> dict[str, Any]:
    """Download an image (or discover best static article image if URL is HTML) and validate."""
    resp, body, final_url = safe_http_get(
        url, max_bytes=MAX_IMAGE_BYTES, accept="image/avif,image/webp,image/png,image/jpeg,text/html;q=0.8,*/*;q=0.5"
    )
    ctype = (resp.headers.get("Content-Type") or "").lower()

    # If the URL is an HTML article page, run static HTML discovery first!
    if "text/html" in ctype or body[:100].lstrip().lower().startswith((b"<!doctype html", b"<html")):
        art = extract_static_article_media(final_url)
        last_err = "No suitable image found in static HTML"
        for cand in art["candidates"]:
            try:
                res = download_and_verify_image(
                    cand["url"],
                    out_path=out_path,
                    source_url=source_url or art["source_url"],
                    source_name=source_name or art["source_name"],
                    title=title or art["title"] or cand.get("alt", ""),
                    min_dim=min_dim,
                )
                if art.get("rights_note"):
                    res["rights_note"] = art["rights_note"]
                res["discovery_method"] = "static_html"
                return res
            except Exception as exc:
                last_err = str(exc)
                continue
        raise MediaBlockedError("NO_STATIC_IMAGE", last_err)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_suffix(out_path.suffix + ".part")
    try:
        tmp_path.write_bytes(body)
        info = inspect_image_file(tmp_path)
        if info["width"] < min_dim or info["height"] < min_dim:
            raise MediaBlockedError(
                "LOW_RESOLUTION",
                f"Image too small ({info['width']}x{info['height']} < {min_dim}px)",
            )
        # Normalize extension if saving as .jpg/.png cleanly
        with Image.open(tmp_path) as img:
            ext = out_path.suffix.lower()
            if ext in (".jpg", ".jpeg"):
                img.convert("RGB").save(out_path, format="JPEG", quality=92, optimize=True)
            elif ext == ".png":
                img.save(out_path, format="PNG", optimize=True)
            else:
                shutil.move(str(tmp_path), str(out_path))
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise

    final_info = inspect_image_file(out_path)
    eff_source_url = source_url or final_url
    return {
        "ok": True,
        "file": str(out_path),
        "media_type": "image",
        "source_name": source_name or urlparse(eff_source_url).netloc,
        "title": title or out_path.stem,
        "source_url": eff_source_url,
        "direct_asset_url": final_url,
        "discovery_method": "direct_image",
        **final_info,
    }


def _find_host_browser() -> str:
    for cand in BROWSER_CANDIDATES:
        if Path(cand).is_file():
            return cand
    raise MediaBlockedError("NO_BROWSER", "No local Chrome/Edge/headless-shell binary found")


def capture_article_screenshot(
    url: str,
    out_path: Path,
    selector: str | None = None,
    width: int = 1280,
    height: int = 1440,
    full_page: bool = False,
    timeout_ms: int = 22000,
) -> dict[str, Any]:
    """Capture an isolated anonymous JS-rendered article screenshot using host Chrome."""
    safe_url = validate_public_url(url)
    host = (urlparse(safe_url).hostname or "").lower()
    _pace_host(host)
    exe = _find_host_browser()

    from playwright.sync_api import sync_playwright

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=exe,
            headless=True,
            args=["--disable-blink-features=AutomationControlled", "--no-first-run"],
        )
        # Strictly isolated anonymous context (no cookies, no profile, no storage)
        context = browser.new_context(
            viewport={"width": width, "height": height},
            device_scale_factor=2,
            user_agent=USER_AGENT,
            locale="th-TH",
        )
        page = context.new_page()

        # Block requests to private/internal targets inside the browser as well
        def _route_guard(route):
            req_url = route.request.url
            if req_url.startswith(("http://", "https://")):
                try:
                    validate_public_url(req_url)
                except MediaBlockedError:
                    route.abort("blockedbyclient")
                    return
            route.continue_()

        page.route("**/*", _route_guard)
        try:
            resp = page.goto(safe_url, wait_until="domcontentloaded", timeout=timeout_ms)
            if resp and resp.status in (401, 402, 403, 429):
                raise MediaBlockedError("BLOCKED_ACCESS", f"Browser received HTTP {resp.status} for {safe_url}")

            page.wait_for_load_state("networkidle", timeout=min(8000, timeout_ms))
        except MediaBlockedError:
            context.close()
            browser.close()
            raise
        except Exception:
            # networkidle timeout is fine if main content is loaded
            pass

        try:
            page.evaluate("() => document.fonts ? document.fonts.ready : Promise.resolve()")
        except Exception:
            pass

        html = page.content()
        blocked = detect_html_block(html)
        if blocked:
            context.close()
            browser.close()
            raise MediaBlockedError(blocked, f"Browser hit {blocked} on {page.url}")

        final_url = page.url
        title = page.title() or ""
        meta = page.evaluate(
            """() => {
                const ogSite = document.querySelector('meta[property="og:site_name"]')?.content || '';
                const h1 = document.querySelector('article h1, main h1, h1')?.innerText?.trim() || '';
                const pub = document.querySelector('meta[property="article:published_time"]')?.content
                          || document.querySelector('time')?.getAttribute('datetime')
                          || document.querySelector('time')?.innerText?.trim() || '';
                return { ogSite, h1, pub };
            }"""
        )

        # Hide sticky cookie banners minimally only if needed? No — preserve real unmodified screenshot!
        if selector:
            el = page.locator(selector).first
            el.wait_for(state="visible", timeout=6000)
            el.screenshot(path=str(out_path))
        else:
            page.screenshot(path=str(out_path), full_page=full_page)

        context.close()
        browser.close()

    info = inspect_image_file(out_path)
    return {
        "ok": True,
        "file": str(out_path),
        "media_type": "screenshot",
        "source_name": (meta.get("ogSite") or urlparse(final_url).netloc).strip(),
        "title": (meta.get("h1") or title or out_path.stem).strip(),
        "published_date": (meta.get("pub") or "").strip(),
        "source_url": final_url,
        "browser_binary": exe,
        **info,
    }


def _classify_video_source(url: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    if any(k in host for k in ("youtube.com", "youtu.be")):
        return "youtube"
    if any(k in host for k in ("bbc.", "reuters.", "apnews.", "cnn.", "thaipbs.", "thairath.", "thestandard.", "bbc.co.uk", "aljazeera.", "npr.org")):
        return "news"
    return "general"


def probe_video_file(path: Path) -> dict[str, Any]:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration,size",
            "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate",
            "-of", "json",
            str(path),
        ],
        text=True,
    )
    data = json.loads(out)
    vstream = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    astream = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)
    return {
        "duration": round(float(data.get("format", {}).get("duration", 0.0)), 3),
        "bytes": int(data.get("format", {}).get("size", path.stat().st_size)),
        "video_codec": vstream.get("codec_name", ""),
        "width": vstream.get("width", 0),
        "height": vstream.get("height", 0),
        "r_frame_rate": vstream.get("r_frame_rate", ""),
        "has_audio": astream is not None,
    }


def fetch_public_video(
    url: str,
    out_path: Path,
    start_s: float = 0.0,
    end_s: float = 5.0,
    keep_audio: bool = False,
    max_height: int = 1080,
) -> dict[str, Any]:
    """Inspect metadata via yt-dlp, download bounded range, locally trim/mute via FFmpeg, verify via ffprobe."""
    safe_url = validate_public_url(url)
    category = _classify_video_source(safe_url)
    host = (urlparse(safe_url).hostname or "").lower()
    _pace_host(host)

    # 1. Check metadata & availability anonymously first
    meta_proc = subprocess.run(
        ["yt-dlp", "--no-playlist", "--no-cookies", "--dump-json", "--skip-download", safe_url],
        capture_output=True,
        text=True,
        timeout=35,
    )
    if meta_proc.returncode != 0:
        err = (meta_proc.stderr or meta_proc.stdout).strip()[:400]
        low = err.lower()
        code = "BLOCKED_LOGIN" if ("sign in" in low or "cookies" in low or "login" in low) else (
            "BLOCKED_DRM" if "drm" in low else "VIDEO_UNAVAILABLE"
        )
        raise MediaBlockedError(code, f"yt-dlp metadata failed ({category}): {err}")

    meta = json.loads(meta_proc.stdout.splitlines()[0])
    total_dur = float(meta.get("duration") or 0.0)
    if total_dur > 0:
        start_s = max(0.0, min(start_s, max(0.0, total_dur - 1.0)))
        end_s = max(start_s + 0.5, min(end_s, total_dur))
    clip_len = max(0.5, end_s - start_s)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="media_vid_") as td:
        tmp_tpl = str(Path(td) / "raw.%(ext)s")
        fmt_sel = f"bv*[height<={max_height}][ext=mp4]/b[height<={max_height}][ext=mp4]/bv*[height<={max_height}]/b[height<={max_height}]/best"
        dl_cmd = [
            "yt-dlp",
            "--no-playlist",
            "--no-cookies",
            "--max-filesize", "80M",
            "-f", fmt_sel,
            "--download-sections", f"*{start_s:.2f}-{end_s:.2f}",
            "--force-keyframes-at-cuts",
            "-o", tmp_tpl,
            safe_url,
        ]
        dl_proc = subprocess.run(dl_cmd, capture_output=True, text=True, timeout=90)
        raw_files = [p for p in Path(td).iterdir() if p.is_file() and not p.name.endswith(".part")]

        used_section = True
        def _transcode(src: Path, seek_s: float) -> bool:
            ff_cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
            if seek_s > 0:
                ff_cmd += ["-ss", f"{seek_s:.3f}"]
            ff_cmd += [
                "-i", str(src),
                "-t", f"{clip_len:.3f}",
                "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart",
            ]
            if keep_audio:
                ff_cmd += ["-c:a", "aac", "-b:a", "128k"]
            else:
                ff_cmd += ["-an"]
            ff_cmd.append(str(out_path))
            return subprocess.run(ff_cmd, capture_output=True, text=True).returncode == 0

        encoded = False
        if dl_proc.returncode == 0 and raw_files:
            encoded = _transcode(raw_files[0], 0.0)

        if not encoded:
            # Fallback: bounded full download (<=180s) + local FFmpeg trim
            if total_dur > 180:
                raise MediaBlockedError("VIDEO_TOO_LONG", f"Range download failed and video is {total_dur}s (>180s)")
            for f in Path(td).iterdir():
                f.unlink(missing_ok=True)
            used_section = False
            dl_cmd2 = [
                "yt-dlp",
                "--no-playlist",
                "--no-cookies",
                "--max-filesize", "80M",
                "-f", fmt_sel,
                "-o", tmp_tpl,
                safe_url,
            ]
            dl_proc2 = subprocess.run(dl_cmd2, capture_output=True, text=True, timeout=90)
            raw_files = [p for p in Path(td).iterdir() if p.is_file() and not p.name.endswith(".part")]
            if dl_proc2.returncode != 0 or not raw_files:
                err_txt = (dl_proc2.stderr or dl_proc.stderr)[:400]
                if "429" in err_txt or "too many requests" in err_txt.lower():
                    _RATE_LIMITED_HOSTS[host] = time.monotonic() + 60.0
                    raise MediaBlockedError("RATE_LIMITED", err_txt)
                raise MediaBlockedError("VIDEO_DOWNLOAD_FAILED", err_txt)
            if not _transcode(raw_files[0], start_s):
                raise MediaBlockedError("VIDEO_TRANSCODE_FAILED", f"FFmpeg failed to transcode {raw_files[0].name}")

    probe = probe_video_file(out_path)
    if probe["width"] <= 0 or probe["duration"] <= 0:
        raise MediaBlockedError("VIDEO_DECODE_FAILED", f"ffprobe reported invalid video stream: {probe}")

    watch_url = meta.get("webpage_url") or safe_url
    return {
        "ok": True,
        "file": str(out_path),
        "media_type": "video",
        "video_category": category,
        "source_name": (meta.get("uploader") or meta.get("channel") or meta.get("extractor_key") or urlparse(watch_url).netloc),
        "title": (meta.get("title") or out_path.stem).strip(),
        "source_url": watch_url,
        "source_in": round(start_s, 3),
        "source_out": round(end_s, 3),
        "audio_muted": not keep_audio,
        "range_download_used": used_section,
        "sha256": compute_sha256(out_path),
        **probe,
    }


def build_media_plan(
    request_path: Path,
    project_dir: Path,
    skip_research: bool = False,
    changed_beats: set[str] | None = None,
) -> dict[str, Any]:
    """Execute beat-level research, save assets/scene_XX, credits.json & media_plan.json."""
    req = json.loads(request_path.read_text(encoding="utf-8"))
    fps = int(req.get("fps", 60))
    time_unit = req.get("time_unit", "seconds")
    beats = req.get("beats", [])

    plan_path = project_dir / "media_plan.json"
    existing_by_beat: dict[str, dict[str, Any]] = {}
    if plan_path.is_file():
        try:
            old_plan = json.loads(plan_path.read_text(encoding="utf-8"))
            for item in old_plan.get("placements", []):
                existing_by_beat[item["beat_id"]] = item
        except Exception:
            pass

    seen_hashes: set[str] = set()
    seen_dhashes: list[str] = []
    placements: list[dict[str, Any]] = []
    credits_by_scene: dict[str, list[dict[str, Any]]] = {}
    external_calls = 0
    failures: list[dict[str, Any]] = []

    seq = 0
    for beat in beats:
        scene_id = beat["scene_id"]
        beat_id = beat["beat_id"]
        t_start = float(beat["timeline_start"])
        t_end = float(beat["timeline_end"])
        media_type = beat.get("media_type", "image")
        layer = beat.get("layer", "broll")
        crop_mode = beat.get("crop_mode", "cover")
        reason = beat.get("placement_reason", "")
        locked = bool(beat.get("locked", False))
        supplied_file = beat.get("supplied_file")

        # 1. Explicit supplied local footage -> zero external calls
        if supplied_file:
            seq += 1
            placements.append({
                "sequence": seq,
                "scene_id": scene_id,
                "beat_id": beat_id,
                "asset_id": f"{scene_id}_{beat_id}_local",
                "file": supplied_file.replace("\\", "/"),
                "media_type": media_type,
                "timeline_start": t_start,
                "timeline_end": t_end,
                "start_frame": int(round(t_start * fps)),
                "end_frame": int(round(t_end * fps)),
                "source_in": float(beat.get("source_in", 0.0)),
                "source_out": float(beat.get("source_out", max(0.0, t_end - t_start))),
                "layer": layer,
                "crop_mode": crop_mode,
                "placement_reason": reason or "user-supplied local footage",
                "credit_ref": None,
                "status": "SUPPLIED_LOCAL",
                "locked": locked,
            })
            continue

        # 2. Revision reuse: preserve locked or unchanged valid beats with zero external calls
        prev = existing_by_beat.get(beat_id)
        if prev and (locked or (changed_beats is not None and beat_id not in changed_beats)):
            prev_file = project_dir / prev["file"]
            if prev.get("status") in ("READY", "REUSED") and prev_file.is_file():
                seq += 1
                reused = dict(prev)
                reused["sequence"] = seq
                reused["status"] = "REUSED"
                placements.append(reused)
                # Keep previous credit entry if present
                scene_cred_file = project_dir / "assets" / scene_id / "credits.json"
                if scene_cred_file.is_file():
                    for c in json.loads(scene_cred_file.read_text(encoding="utf-8")):
                        if c.get("file") == reused["file"]:
                            credits_by_scene.setdefault(scene_id, []).append(c)
                continue

        # 3. Explicit skip -> zero external calls
        if skip_research or beat.get("skip_research"):
            seq += 1
            placements.append({
                "sequence": seq,
                "scene_id": scene_id,
                "beat_id": beat_id,
                "asset_id": f"{scene_id}_{beat_id}_fallback",
                "file": None,
                "media_type": media_type,
                "timeline_start": t_start,
                "timeline_end": t_end,
                "start_frame": int(round(t_start * fps)),
                "end_frame": int(round(t_end * fps)),
                "source_in": 0.0,
                "source_out": round(t_end - t_start, 3),
                "layer": layer,
                "crop_mode": crop_mode,
                "placement_reason": reason,
                "credit_ref": None,
                "status": "SKIPPED_EXPLICIT",
                "locked": locked,
            })
            continue

        # 4. External public sourcing (up to 2 query reformulations)
        seq += 1
        scene_dir = project_dir / "assets" / scene_id
        scene_dir.mkdir(parents=True, exist_ok=True)
        slug = sanitize_slug(beat.get("slug") or beat_id)
        ext = ".png" if media_type == "screenshot" else (".mp4" if media_type == "video" else ".jpg")
        rel_file = f"assets/{scene_id}/{seq:03d}_{slug}{ext}"
        abs_file = project_dir / rel_file

        queries = list(beat.get("queries") or [])[:3]  # initial + up to 2 reformulations
        direct_urls = list(beat.get("direct_urls") or [])
        accepted: dict[str, Any] | None = None
        beat_errors: list[dict[str, str]] = []

        # Try explicit direct public URLs first if provided by the AI editor
        for du in direct_urls:
            external_calls += 1
            try:
                if media_type == "screenshot":
                    res = capture_article_screenshot(du, abs_file)
                elif media_type == "video":
                    res = fetch_public_video(
                        du,
                        abs_file,
                        start_s=float(beat.get("source_in", 0.0)),
                        end_s=float(beat.get("source_out", 4.0)),
                        keep_audio=bool(beat.get("keep_audio", False)),
                    )
                else:
                    res = download_and_verify_image(du, abs_file)

                if res.get("sha256") in seen_hashes:
                    beat_errors.append({"url": du, "error": "DUPLICATE_SHA256"})
                    abs_file.unlink(missing_ok=True)
                    continue
                if res.get("dhash") and any(hamming_hex(res["dhash"], dh) <= 4 for dh in seen_dhashes):
                    beat_errors.append({"url": du, "error": "DUPLICATE_PERCEPTUAL"})
                    abs_file.unlink(missing_ok=True)
                    continue
                accepted = res
                break
            except Exception as exc:
                code = getattr(exc, "code", type(exc).__name__)
                beat_errors.append({"url": du, "code": code, "error": str(exc)})

        # Otherwise search via ddgs across queries (max 2 reformulations)
        if not accepted:
            for q in queries:
                external_calls += 1
                try:
                    stype = "videos" if media_type == "video" else ("news" if media_type == "screenshot" else "images")
                    sres = run_ddgs_search(stype, q, max_results=6, region=beat.get("region", "wt-wt"))
                except Exception as exc:
                    beat_errors.append({"query": q, "code": "SEARCH_FAILED", "error": str(exc)})
                    continue

                for cand in sres.get("results", []):
                    cand_url = cand.get("image_url") if stype == "images" else cand.get("url")
                    if not cand_url:
                        continue
                    external_calls += 1
                    try:
                        if media_type == "screenshot":
                            res = capture_article_screenshot(cand_url, abs_file)
                        elif media_type == "video":
                            res = fetch_public_video(
                                cand_url,
                                abs_file,
                                start_s=float(beat.get("source_in", 0.0)),
                                end_s=float(beat.get("source_out", 4.0)),
                                keep_audio=bool(beat.get("keep_audio", False)),
                            )
                        else:
                            res = download_and_verify_image(
                                cand_url,
                                abs_file,
                                source_url=cand.get("source_url") or cand_url,
                                source_name=cand.get("source_name"),
                                title=cand.get("title"),
                            )
                        if res.get("sha256") in seen_hashes:
                            beat_errors.append({"url": cand_url, "error": "DUPLICATE_SHA256"})
                            abs_file.unlink(missing_ok=True)
                            continue
                        if res.get("dhash") and any(hamming_hex(res["dhash"], dh) <= 4 for dh in seen_dhashes):
                            beat_errors.append({"url": cand_url, "error": "DUPLICATE_PERCEPTUAL"})
                            abs_file.unlink(missing_ok=True)
                            continue
                        accepted = res
                        break
                    except Exception as exc:
                        code = getattr(exc, "code", type(exc).__name__)
                        beat_errors.append({"url": cand_url, "code": code, "error": str(exc)})
                        continue
                if accepted:
                    break

        if accepted:
            seen_hashes.add(accepted["sha256"])
            if accepted.get("dhash"):
                seen_dhashes.append(accepted["dhash"])

            credit_entry: dict[str, Any] = {
                "file": rel_file,
                "media_type": accepted["media_type"],
                "source_name": accepted["source_name"],
                "title": accepted["title"],
                "source_url": accepted["source_url"],
            }
            if accepted.get("rights_note"):
                credit_entry["rights_note"] = accepted["rights_note"]
            credits_by_scene.setdefault(scene_id, []).append(credit_entry)

            placements.append({
                "sequence": seq,
                "scene_id": scene_id,
                "beat_id": beat_id,
                "asset_id": f"{scene_id}_{seq:03d}_{slug}",
                "file": rel_file,
                "media_type": accepted["media_type"],
                "timeline_start": t_start,
                "timeline_end": t_end,
                "start_frame": int(round(t_start * fps)),
                "end_frame": int(round(t_end * fps)),
                "source_in": float(accepted.get("source_in", 0.0)),
                "source_out": float(accepted.get("source_out", round(t_end - t_start, 3))),
                "layer": layer,
                "crop_mode": crop_mode,
                "placement_reason": reason,
                "credit_ref": f"assets/{scene_id}/credits.json#{rel_file}",
                "status": "READY",
                "locked": locked,
            })
        else:
            failures.append({"scene_id": scene_id, "beat_id": beat_id, "errors": beat_errors})
            placements.append({
                "sequence": seq,
                "scene_id": scene_id,
                "beat_id": beat_id,
                "asset_id": f"{scene_id}_{beat_id}_fallback",
                "file": None,
                "media_type": media_type,
                "timeline_start": t_start,
                "timeline_end": t_end,
                "start_frame": int(round(t_start * fps)),
                "end_frame": int(round(t_end * fps)),
                "source_in": 0.0,
                "source_out": round(t_end - t_start, 3),
                "layer": layer,
                "crop_mode": crop_mode,
                "placement_reason": reason,
                "credit_ref": None,
                "status": "FALLBACK_LOCAL",
                "failure_reason": beat_errors[-1] if beat_errors else {"code": "NO_CANDIDATES"},
                "locked": locked,
            })

    # Write per-scene credits.json + single project credits index
    all_credits: list[dict[str, Any]] = []
    for sid, clist in sorted(credits_by_scene.items()):
        # Deduplicate credit entries by file
        dedup = list({c["file"]: c for c in clist}.values())
        sdir = project_dir / "assets" / sid
        sdir.mkdir(parents=True, exist_ok=True)
        (sdir / "credits.json").write_text(json.dumps(dedup, ensure_ascii=False, indent=2), encoding="utf-8")
        all_credits.extend(dedup)

    if all_credits:
        (project_dir / "assets" / "credits.json").write_text(
            json.dumps(all_credits, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    plan_payload = {
        "schema_version": "1.0",
        "time_unit": time_unit,
        "fps": fps,
        "auto_credit_overlay": False,
        "external_calls": external_calls,
        "placements": placements,
        "failures": failures,
    }
    plan_path.write_text(json.dumps(plan_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return plan_payload


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Zero-API-key Public Media Research & Download CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_search = sub.add_parser("search", help="Search public web/news/images/videos via ddgs")
    p_search.add_argument("--type", choices=("web", "news", "images", "videos"), required=True)
    p_search.add_argument("--query", required=True)
    p_search.add_argument("--max", type=int, default=8)
    p_search.add_argument("--region", default="wt-wt")

    p_img = sub.add_parser("fetch-image", help="Download verified image or extract static HTML article image")
    p_img.add_argument("--url", required=True)
    p_img.add_argument("--out", type=Path, required=True)
    p_img.add_argument("--source-url", default=None)
    p_img.add_argument("--source-name", default=None)
    p_img.add_argument("--title", default=None)
    p_img.add_argument("--min-dim", type=int, default=MIN_IMAGE_DIM)

    p_ss = sub.add_parser("screenshot", help="Capture isolated anonymous JS-rendered article screenshot")
    p_ss.add_argument("--url", required=True)
    p_ss.add_argument("--out", type=Path, required=True)
    p_ss.add_argument("--selector", default=None)
    p_ss.add_argument("--width", type=int, default=1280)
    p_ss.add_argument("--height", type=int, default=1440)
    p_ss.add_argument("--full-page", action="store_true")

    p_vid = sub.add_parser("fetch-video", help="Download bounded public video segment via yt-dlp + FFmpeg")
    p_vid.add_argument("--url", required=True)
    p_vid.add_argument("--out", type=Path, required=True)
    p_vid.add_argument("--start", type=float, default=0.0)
    p_vid.add_argument("--end", type=float, default=5.0)
    p_vid.add_argument("--keep-audio", action="store_true")
    p_vid.add_argument("--max-height", type=int, default=1080)

    p_plan = sub.add_parser("plan-build", help="Run beat-level sourcing and write credits.json + media_plan.json")
    p_plan.add_argument("--request", type=Path, required=True)
    p_plan.add_argument("--project-dir", type=Path, required=True)
    p_plan.add_argument("--skip-research", action="store_true")
    p_plan.add_argument("--changed-beats", default=None, help="Comma-separated beat_ids for scoped revision")

    args = parser.parse_args()
    try:
        if args.cmd == "search":
            res = run_ddgs_search(args.type, args.query, max_results=args.max, region=args.region)
        elif args.cmd == "fetch-image":
            res = download_and_verify_image(
                args.url, args.out.resolve(),
                source_url=args.source_url, source_name=args.source_name, title=args.title, min_dim=args.min_dim,
            )
        elif args.cmd == "screenshot":
            res = capture_article_screenshot(
                args.url, args.out.resolve(),
                selector=args.selector, width=args.width, height=args.height, full_page=args.full_page,
            )
        elif args.cmd == "fetch-video":
            res = fetch_public_video(
                args.url, args.out.resolve(),
                start_s=args.start, end_s=args.end, keep_audio=args.keep_audio, max_height=args.max_height,
            )
        elif args.cmd == "plan-build":
            changed = set(x.strip() for x in args.changed_beats.split(",") if x.strip()) if args.changed_beats else None
            res = build_media_plan(
                args.request.resolve(), args.project_dir.resolve(),
                skip_research=args.skip_research, changed_beats=changed,
            )
        else:
            raise ValueError(f"Unknown command: {args.cmd}")
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    except MediaBlockedError as exc:
        print(json.dumps({"ok": False, "code": exc.code, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2
    except Exception as exc:
        print(json.dumps({"ok": False, "code": type(exc).__name__, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
