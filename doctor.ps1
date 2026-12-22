<#
.SYNOPSIS
    Read-only health check for AI Video Studio (v1.1.0+).
.DESCRIPTION
    Verifies installed version, Global Skills, Python .venv packages, CUDA DLLs,
    host Chrome/Edge browser, and core system CLI binaries (FFmpeg, yt-dlp, Node, Python, Git).
#>
$ErrorActionPreference = "Continue"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$SkillsDst = Join-Path $env:USERPROFILE ".gemini\config\skills"
$StudioRoot = Join-Path $env:USERPROFILE ".gemini\antigravity\scratch\video-studio"
$VenvPy = Join-Path $StudioRoot ".venv\Scripts\python.exe"

$RepoVer = if (Test-Path (Join-Path $RepoRoot "VERSION")) { (Get-Content (Join-Path $RepoRoot "VERSION") -Raw).Trim() } else { "unknown" }
$InstVer = if (Test-Path (Join-Path $StudioRoot ".installed_version")) { (Get-Content (Join-Path $StudioRoot ".installed_version") -Raw).Trim() } else { "not stamped" }

$failures = 0

function Report-Ok([string]$label, [string]$detail) {
    Write-Host ("  [OK]   {0,-24} {1}" -f $label, $detail) -ForegroundColor Green
}
function Report-Warn([string]$label, [string]$detail) {
    Write-Host ("  [WARN] {0,-24} {1}" -f $label, $detail) -ForegroundColor Yellow
}
function Report-Fail([string]$label, [string]$detail) {
    $script:failures++
    Write-Host ("  [FAIL] {0,-24} {1}" -f $label, $detail) -ForegroundColor Red
}

Write-Host "=== AI Video Studio Doctor ===" -ForegroundColor Cyan
Write-Host "  Repo Version     : v$RepoVer"
Write-Host "  Installed Version: v$InstVer"
if ($InstVer -ne $RepoVer) {
    Report-Warn "Version Sync" "Run .\install.ps1 -SkipVenv -SkipPath to update installed files to v$RepoVer"
} else {
    Report-Ok "Version Sync" "Installed matches repo (v$RepoVer)"
}

Write-Host "`n[1] Core System Binaries" -ForegroundColor Cyan
foreach ($cmd in @("python", "node", "npm", "git", "ffmpeg", "ffprobe", "yt-dlp")) {
    $c = Get-Command $cmd -ErrorAction SilentlyContinue
    if ($c) { Report-Ok $cmd $c.Source } else { Report-Fail $cmd "Not found on PATH" }
}

Write-Host "`n[2] Host Browser (Playwright Anonymous Screenshots)" -ForegroundColor Cyan
$browsers = @(
    "C:\Program Files\Google\Chrome\Application\chrome.exe",
    "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
)
$foundBrowser = $browsers | Where-Object { Test-Path $_ } | Select-Object -First 1
if ($foundBrowser) {
    Report-Ok "Host Browser" $foundBrowser
} else {
    Report-Fail "Host Browser" "Neither Chrome nor Edge found"
}

Write-Host "`n[3] Global Skills" -ForegroundColor Cyan
foreach ($sk in @("ai-video-studio", "hybrid-creator-capcut", "media-research", "ffmpeg-audio-cut", "motion-graphics-router")) {
    $p = Join-Path $SkillsDst "$sk\SKILL.md"
    if (Test-Path $p) { Report-Ok $sk $p } else { Report-Fail $sk "Missing (run .\install.ps1)" }
}
$watchPy = Join-Path $SkillsDst "watch\scripts\watch.py"
if (Test-Path $watchPy) {
    Report-Ok "watch (optional)" $watchPy
} else {
    Report-Warn "watch (optional)" "Not installed (run .\install.ps1 -WithWatch to install)"
}

Write-Host "`n[4] Shared Python .venv & Packages" -ForegroundColor Cyan
if (-not (Test-Path $VenvPy)) {
    Report-Fail ".venv" "Missing at $VenvPy (run .\install.ps1)"
} else {
    Report-Ok ".venv" $VenvPy
    $pyCheck = @'
import ctypes, importlib.metadata as md, json, os, site
from pathlib import Path

for root in list(site.getsitepackages()) + [site.getusersitepackages()]:
    nd = Path(root) / "nvidia"
    if nd.is_dir():
        for b in nd.glob("*/bin"):
            os.environ["PATH"] = f"{b};{os.environ.get('PATH', '')}"
            try: os.add_dll_directory(str(b))
            except Exception: pass

out = {"packages": {}, "cuda_ready": False}
for pkg in ["faster-whisper", "av", "ddgs", "playwright", "beautifulsoup4", "lxml", "pillow", "numpy", "soundfile", "requests"]:
    try: out["packages"][pkg] = md.version(pkg)
    except Exception: out["packages"][pkg] = None

try:
    import ctranslate2
    if ctranslate2.get_cuda_device_count() > 0:
        ctypes.WinDLL("cublas64_12.dll")
        ctypes.WinDLL("cudnn_ops64_9.dll")
        out["cuda_ready"] = True
except Exception:
    out["cuda_ready"] = False

print(json.dumps(out))
'@
    $rawJson = ($pyCheck | & $VenvPy -)
    if ($LASTEXITCODE -ne 0 -or -not $rawJson) {
        Report-Fail ".venv probe" "Python environment probe failed"
    } else {
        $res = $rawJson | ConvertFrom-Json
        foreach ($prop in $res.packages.PSObject.Properties) {
            if ($prop.Value) {
                if ($prop.Name -eq "av" -and ([int]($prop.Value.Split(".")[0]) -ge 17)) {
                    Report-Warn "av" "$($prop.Value) (PyAV >=17 breaks faster-whisper decode_audio; pin av<17)"
                } else {
                    Report-Ok $prop.Name $prop.Value
                }
            } else {
                Report-Fail $prop.Name "Not installed in .venv"
            }
        }
        if ($res.cuda_ready) {
            Report-Ok "Whisper CUDA" "NVIDIA GPU + cuBLAS/cuDNN ready (int8_float16)"
        } else {
            Report-Warn "Whisper CUDA" "Not enabled (runs cleanly on CPU int8; pass -WithCuda for NVIDIA GPU)"
        }
    }
}

Write-Host "`n[5] Shared Studio Scripts" -ForegroundColor Cyan
foreach ($sc in @("whisper_cut.py", "media_research.py", "master_audio.py", "qc_frames.py", "silence_cut.py", "beat_sync.py", "export_draft.py")) {
    $sp = Join-Path $StudioRoot "scripts\$sc"
    if (Test-Path $sp) { Report-Ok $sc "Ready" } else { Report-Fail $sc "Missing in $StudioRoot\scripts" }
}

Write-Host ""
if ($failures -eq 0) {
    Write-Host "ALL CORE CHECKS PASSED! AI Video Studio v$RepoVer is ready." -ForegroundColor Green
    exit 0
} else {
    Write-Host "$failures core check(s) failed. Follow hints above and re-run .\doctor.ps1." -ForegroundColor Red
    exit 1
}
