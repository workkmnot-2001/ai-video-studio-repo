<#
.SYNOPSIS
    Portable Windows installer for AI Video Studio Global Skills & local Python toolkit.
.DESCRIPTION
    Idempotently installs:
      1. Global Skills into $env:USERPROFILE\.gemini\config\skills\
      2. Shared scripts into $env:USERPROFILE\.gemini\antigravity\scratch\video-studio\scripts\
      3. Isolated Python .venv + requirements.txt (optional -WithCuda / -WithCapCut)
      4. Optional bradautomates/claude-video 'watch' skill (-WithWatch)
      5. Lightweight .cmd CLI shims (whisper-local, media-research, master-audio, qc-frames, watch-video) on User PATH
#>
param(
    [switch]$WithCuda,
    [switch]$WithCapCut,
    [switch]$WithWatch,
    [switch]$SkipVenv,
    [switch]$SkipPath
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$VersionFile = Join-Path $RepoRoot "VERSION"
$Version = if (Test-Path $VersionFile) { (Get-Content $VersionFile -Raw).Trim() } else { "dev" }

$SkillsDst = Join-Path $env:USERPROFILE ".gemini\config\skills"
$StudioRoot = Join-Path $env:USERPROFILE ".gemini\antigravity\scratch\video-studio"
$ScriptsDst = Join-Path $StudioRoot "scripts"
$BinDst = Join-Path $StudioRoot "bin"
$VenvDir = Join-Path $StudioRoot ".venv"
$VenvPy = Join-Path $VenvDir "Scripts\python.exe"

Write-Host "=== AI Video Studio Installer (v$Version) ===" -ForegroundColor Cyan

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
    Write-Host "  [Skill]   Installed $($_.Name) -> $dstMd"
}

# 1b. Optionally install bradautomates/claude-video 'watch' skill if missing
$WatchSkillDir = Join-Path $SkillsDst "watch"
if ($WithWatch -and -not (Test-Path (Join-Path $WatchSkillDir "scripts\watch.py"))) {
    Write-Host "  [Watch]   Installing bradautomates/claude-video watch skill ..."
    $tmpClone = Join-Path $env:TEMP ("claude_video_" + [Guid]::NewGuid().ToString("N"))
    try {
        git clone --depth 1 https://github.com/bradautomates/claude-video.git $tmpClone
        if ($LASTEXITCODE -eq 0 -and (Test-Path (Join-Path $tmpClone "skills\watch"))) {
            New-Item -ItemType Directory -Force -Path $WatchSkillDir | Out-Null
            Copy-Item (Join-Path $tmpClone "skills\watch\*") -Destination $WatchSkillDir -Recurse -Force
            Write-Host "  [Watch]   Installed watch skill -> $WatchSkillDir" -ForegroundColor Green
        } else {
            Write-Host "  [Watch]   Skipped (git clone failed)" -ForegroundColor Yellow
        }
    } finally {
        if (Test-Path $tmpClone) { Remove-Item -Recurse -Force $tmpClone -ErrorAction SilentlyContinue }
    }
}

# 2. Copy Shared Scripts
New-Item -ItemType Directory -Force -Path $ScriptsDst, $BinDst | Out-Null
Copy-Item (Join-Path $RepoRoot "scripts\*.py") -Destination $ScriptsDst -Force
Write-Host "  [Scripts] Installed Python scripts -> $ScriptsDst"

# 3. Create / Update Python .venv
if (-not $SkipVenv) {
    if (-not (Test-Path $VenvPy)) {
        Write-Host "  [Python]  Creating virtual environment at $VenvDir ..."
        python -m venv $VenvDir
    }
    Write-Host "  [Python]  Installing dependencies from requirements.txt ..."
    & $VenvPy -m pip install --upgrade pip
    & $VenvPy -m pip install -r (Join-Path $RepoRoot "requirements.txt")
    if ($WithCuda) {
        Write-Host "  [CUDA]    Installing nvidia-cublas-cu12 and nvidia-cudnn-cu12 ..."
        & $VenvPy -m pip install nvidia-cublas-cu12 nvidia-cudnn-cu12
    }
    if ($WithCapCut) {
        Write-Host "  [CapCut]  Installing librosa for beat-sync analysis ..."
        & $VenvPy -m pip install librosa
    }
}

# 4. Write .cmd shims (Playwright reuses host Chrome/Edge; zero duplicate browser download)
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
"$VenvPy" "$ScriptsDst\master_audio.py" %*
"@ | Set-Content -Path (Join-Path $BinDst "master-audio.cmd") -Encoding ASCII

@"
@echo off
"$VenvPy" "$ScriptsDst\qc_frames.py" %*
"@ | Set-Content -Path (Join-Path $BinDst "qc-frames.cmd") -Encoding ASCII

@"
@echo off
setlocal
if not defined WATCH_ENGINE set WATCH_ENGINE=local
if not defined WATCH_WHISPER_BACKEND set WATCH_WHISPER_BACKEND=none
python "$env:USERPROFILE\.gemini\config\skills\watch\scripts\watch.py" %*
endlocal
"@ | Set-Content -Path (Join-Path $BinDst "watch-video.cmd") -Encoding ASCII

Write-Host "  [Shims]   Created whisper-local, media-research, master-audio, qc-frames, watch-video in $BinDst"

# 5. Stamp installed version
[System.IO.File]::WriteAllText((Join-Path $StudioRoot ".installed_version"), $Version, [System.Text.UTF8Encoding]::new($false))

# 6. Add BinDst to User PATH idempotently
if (-not $SkipPath) {
    $current = [Environment]::GetEnvironmentVariable("Path", "User")
    $parts = @()
    if ($current) { $parts = $current.Split(";") | Where-Object { $_ -ne "" } }
    $exists = $parts | Where-Object { $_.TrimEnd("\").ToLowerInvariant() -eq $BinDst.TrimEnd("\").ToLowerInvariant() }
    if (-not $exists) {
        $newPath = ($parts + $BinDst) -join ";"
        [Environment]::SetEnvironmentVariable("Path", $newPath, "User")
        Write-Host "  [PATH]    Added $BinDst to User PATH (restart terminal to pick up)"
    } else {
        Write-Host "  [PATH]    $BinDst already present in User PATH"
    }
}

Write-Host "`nDone! Installed AI Video Studio v$Version. Run .\doctor.ps1 to verify." -ForegroundColor Green
