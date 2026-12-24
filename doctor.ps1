<#
.SYNOPSIS
    Read-only comprehensive health check for AI Video Studio (v2.0+).
.DESCRIPTION
    Reports installed version, required & optional dependencies, rendering engines,
    GPU acceleration & fallback modes, local media/audio/QC capabilities, Global Skills,
    and private style-memory / media-library status.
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
    Write-Host ("  [OK]   {0,-26} {1}" -f $label, $detail) -ForegroundColor Green
}
function Report-Warn([string]$label, [string]$detail) {
    Write-Host ("  [WARN] {0,-26} {1}" -f $label, $detail) -ForegroundColor Yellow
}
function Report-Info([string]$label, [string]$detail) {
    Write-Host ("  [OPT]  {0,-26} {1}" -f $label, $detail) -ForegroundColor DarkCyan
}
function Report-Fail([string]$label, [string]$detail) {
    $script:failures++
    Write-Host ("  [FAIL] {0,-26} {1}" -f $label, $detail) -ForegroundColor Red
}

Write-Host "=== AI Video Studio Doctor (v$RepoVer) ===" -ForegroundColor Cyan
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

Write-Host "`n[2] Host Browser & Rendering Engines" -ForegroundColor Cyan
$browsers = @(
    "C:\Program Files\Google\Chrome\Application\chrome.exe",
    "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
)
$foundBrowser = $browsers | Where-Object { Test-Path $_ } | Select-Object -First 1
if ($foundBrowser) { Report-Ok "Host Browser" $foundBrowser } else { Report-Fail "Host Browser" "Neither Chrome nor Edge found" }

foreach ($eng in @("remotion-app", "hyperframes-app", "motion-canvas-app", "revideo-app", "manim-projects")) {
    $ep = Join-Path $StudioRoot $eng
    if (Test-Path $ep) { Report-Ok $eng $ep } else { Report-Info $eng "Not installed (optional rendering engine)" }
}

Write-Host "`n[3] Global Skills (5 Core + Progressive References + Optional Watch)" -ForegroundColor Cyan
foreach ($sk in @("ai-video-studio", "hybrid-creator-capcut", "media-research", "ffmpeg-audio-cut", "motion-graphics-router")) {
    $p = Join-Path $SkillsDst "$sk\SKILL.md"
    if (Test-Path $p) { Report-Ok $sk $p } else { Report-Fail $sk "Missing (run .\install.ps1)" }
}
foreach ($refName in @("craft_and_compositing.md", "style_memory_and_archetypes.md", "production_pipeline.md")) {
    $rp = Join-Path $SkillsDst "ai-video-studio\references\$refName"
    if (Test-Path $rp) { Report-Ok "ref/$refName" $rp } else { Report-Fail "ref/$refName" "Missing (run .\install.ps1 -SkipVenv -SkipPath)" }
}
$watchPy = Join-Path $SkillsDst "watch\scripts\watch.py"
if (Test-Path $watchPy) { Report-Ok "watch (optional)" $watchPy } else { Report-Info "watch (optional)" "Not installed (run .\install.ps1 -WithWatch)" }

Write-Host "`n[4] Python .venv, GPU Acceleration & Optional AI Tools" -ForegroundColor Cyan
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

req = ["faster-whisper", "av", "ddgs", "playwright", "beautifulsoup4", "lxml", "pillow", "numpy", "soundfile", "requests"]
opt = ["scipy", "librosa", "opentimelineio", "pyCapCut", "earshot", "jsonschema", "opencv-python", "scenedetect", "mediapipe", "open-clip-torch", "demucs", "paddleocr", "pythainlp"]
out = {"required": {}, "optional": {}, "cuda_ready": False}
for pkg in req:
    try: out["required"][pkg] = md.version(pkg)
    except Exception: out["required"][pkg] = None
for pkg in opt:
    try: out["optional"][pkg] = md.version(pkg)
    except Exception: out["optional"][pkg] = None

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
        foreach ($prop in $res.required.PSObject.Properties) {
            if ($prop.Value) {
                if ($prop.Name -eq "av" -and ([int]($prop.Value.Split(".")[0]) -ge 17)) {
                    Report-Warn "av" "$($prop.Value) (PyAV >=17 bypassed safely via FFmpeg decode in whisper_cut.py)"
                } else {
                    Report-Ok $prop.Name $prop.Value
                }
            } else {
                Report-Fail $prop.Name "Not installed in .venv"
            }
        }
        if ($res.cuda_ready) {
            Report-Ok "Whisper CUDA" "NVIDIA GPU + cuBLAS/cuDNN ready (int8_float16; CPU int8 fallback active)"
        } else {
            Report-Warn "Whisper CUDA" "Not enabled (fallback mode: CPU int8; pass -WithCuda for NVIDIA GPU)"
        }
        $optInstalled = @()
        $optMissing = @()
        foreach ($prop in $res.optional.PSObject.Properties) {
            if ($prop.Value) { $optInstalled += "$($prop.Name)==$($prop.Value)" }
            else { $optMissing += $prop.Name }
        }
        if ($optInstalled.Count -gt 0) { Report-Ok "Optional Tools Installed" ($optInstalled -join ", ") }
        if ($optMissing.Count -gt 0) { Report-Info "Optional (Builtin Fallback)" ($optMissing -join ", ") }
    }
}

Write-Host "`n[5] Studio v2.1 Scripts, Schemas & Private Local Stores" -ForegroundColor Cyan
$scripts = @(
    "creative_director.py", "style_memory.py", "media_research.py", "media_library.py",
    "reference_analyzer.py", "sound_director.py", "master_audio.py", "qc_frames.py",
    "self_review.py", "visual_compositor.py", "whisper_cut.py", "silence_cut.py", "beat_sync.py", "export_draft.py"
)
foreach ($sc in $scripts) {
    $sp = Join-Path $StudioRoot "scripts\$sc"
    if (Test-Path $sp) { Report-Ok $sc "Ready" } else { Report-Fail $sc "Missing in $StudioRoot\scripts" }
}
$schemaFile = Join-Path $StudioRoot "schemas\v2_schemas.json"
if (Test-Path $schemaFile) { Report-Ok "v2_schemas.json" "Ready" } else { Report-Warn "v2_schemas.json" "Run .\install.ps1 -SkipVenv -SkipPath" }
$motionFile = Join-Path $StudioRoot "templates\motion\motionPrimitives.ts"
if (Test-Path $motionFile) { Report-Ok "motionPrimitives.ts" "Ready" } else { Report-Warn "motionPrimitives.ts" "Run .\install.ps1 -SkipVenv -SkipPath" }

$memDir = Join-Path $StudioRoot "memory"
$libDir = Join-Path $StudioRoot "media_library"
$memDetail = if (Test-Path $memDir) { "$memDir (active, outside repo)" } else { "$memDir (initialized on first use, outside repo)" }
$libDetail = if (Test-Path $libDir) { "$libDir (active, outside repo)" } else { "$libDir (initialized on first use, outside repo)" }
Report-Info "Style Memory Store" $memDetail
Report-Info "Media Library Store" $libDetail

Write-Host ""
if ($failures -eq 0) {
    Write-Host "ALL CORE CHECKS PASSED! AI Video Studio v$RepoVer is ready." -ForegroundColor Green
    exit 0
} else {
    Write-Host "$failures core check(s) failed. Follow hints above and re-run .\doctor.ps1." -ForegroundColor Red
    exit 1
}
