<#
.SYNOPSIS
    Portable Windows installer for the AI Video Studio Global Skills & local Python toolkit.
.DESCRIPTION
    Idempotently installs:
      1. Global Skills into $env:USERPROFILE\.gemini\config\skills\
      2. Shared scripts into $env:USERPROFILE\.gemini\antigravity\scratch\video-studio\scripts\
      3. Isolated Python .venv + requirements.txt (optionally with NVIDIA CUDA runtime wheels)
      4. Lightweight .cmd CLI shims (whisper-local, media-research, watch-video) added to User PATH
    Re-running install.ps1 safely updates skills and scripts without duplicating PATH entries.
#>
param(
    [switch]$WithCuda,
    [switch]$SkipVenv,
    [switch]$SkipPath
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$SkillsDst = Join-Path $env:USERPROFILE ".gemini\config\skills"
$StudioRoot = Join-Path $env:USERPROFILE ".gemini\antigravity\scratch\video-studio"
$ScriptsDst = Join-Path $StudioRoot "scripts"
$BinDst = Join-Path $StudioRoot "bin"
$VenvDir = Join-Path $StudioRoot ".venv"
$VenvPy = Join-Path $VenvDir "Scripts\python.exe"

Write-Host "=== AI Video Studio Installer ===" -ForegroundColor Cyan

# 1. Copy Global Skills (expanding %USERPROFILE% to actual home path for local CLI convenience)
New-Item -ItemType Directory -Force -Path $SkillsDst | Out-Null
Get-ChildItem (Join-Path $RepoRoot "skills") -Directory | ForEach-Object {
    $dstDir = Join-Path $SkillsDst $_.Name
    New-Item -ItemType Directory -Force -Path $dstDir | Out-Null
    $srcMd = Join-Path $_.FullName "SKILL.md"
    $dstMd = Join-Path $dstDir "SKILL.md"
    $content = Get-Content $srcMd -Raw -Encoding UTF8
    $content = $content.Replace("%USERPROFILE%", $env:USERPROFILE)
    [System.IO.File]::WriteAllText($dstMd, $content, [System.Text.UTF8Encoding]::new($false))
    Write-Host "  [Skill] Installed $($_.Name) -> $dstMd"
}

# 2. Copy Shared Scripts
New-Item -ItemType Directory -Force -Path $ScriptsDst, $BinDst | Out-Null
Copy-Item (Join-Path $RepoRoot "scripts\*.py") -Destination $ScriptsDst -Force
Write-Host "  [Scripts] Installed Python scripts -> $ScriptsDst"

# 3. Create / Update Python .venv
if (-not $SkipVenv) {
    if (-not (Test-Path $VenvPy)) {
        Write-Host "  [Python] Creating virtual environment at $VenvDir ..."
        python -m venv $VenvDir
    }
    Write-Host "  [Python] Installing dependencies from requirements.txt ..."
    & $VenvPy -m pip install --upgrade pip
    & $VenvPy -m pip install -r (Join-Path $RepoRoot "requirements.txt")
    if ($WithCuda) {
        Write-Host "  [CUDA] Installing nvidia-cublas-cu12 and nvidia-cudnn-cu12 ..."
        & $VenvPy -m pip install nvidia-cublas-cu12 nvidia-cudnn-cu12
    }
}

# 4. Write .cmd shims (no duplicate browser download; Playwright reuses host Chrome/Edge)
@"
@echo off
"$VenvPy" "$ScriptsDst\whisper_cut.py" %*
"@ | Set-Content -Path (Join-Path $BinDst "whisper-local.cmd") -Encoding ASCII

@"
@echo off
"$VenvPy" "$ScriptsDst\media_research.py" %*
"@ | Set-Content -Path (Join-Path $BinDst "media-research.cmd") -Encoding ASCII

@"
@echo off
setlocal
if not defined WATCH_ENGINE set WATCH_ENGINE=local
if not defined WATCH_WHISPER_BACKEND set WATCH_WHISPER_BACKEND=none
python "$env:USERPROFILE\.gemini\config\skills\watch\scripts\watch.py" %*
endlocal
"@ | Set-Content -Path (Join-Path $BinDst "watch-video.cmd") -Encoding ASCII

Write-Host "  [Shims] Created whisper-local.cmd, media-research.cmd, watch-video.cmd in $BinDst"

# 5. Add BinDst to User PATH idempotently
if (-not $SkipPath) {
    $current = [Environment]::GetEnvironmentVariable("Path", "User")
    $parts = @()
    if ($current) { $parts = $current.Split(";") | Where-Object { $_ -ne "" } }
    $exists = $parts | Where-Object { $_.TrimEnd("\").ToLowerInvariant() -eq $BinDst.TrimEnd("\").ToLowerInvariant() }
    if (-not $exists) {
        $newPath = ($parts + $BinDst) -join ";"
        [Environment]::SetEnvironmentVariable("Path", $newPath, "User")
        Write-Host "  [PATH] Added $BinDst to User PATH (restart terminal to pick up)"
    } else {
        Write-Host "  [PATH] $BinDst already present in User PATH"
    }
}

# 6. Check prerequisite system binaries
Write-Host "`n=== Checking System Prerequisites ===" -ForegroundColor Cyan
foreach ($cmd in @("python", "node", "npm", "git", "ffmpeg", "ffprobe", "yt-dlp")) {
    $found = Get-Command $cmd -ErrorAction SilentlyContinue
    if ($found) {
        Write-Host "  [OK] $cmd -> $($found.Source)" -ForegroundColor Green
    } else {
        Write-Host "  [MISSING] $cmd (install via winget)" -ForegroundColor Yellow
    }
}

Write-Host "`nDone! Invoke /ai-video-studio in any project." -ForegroundColor Green
