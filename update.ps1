<#
.SYNOPSIS
    One-command updater for AI Video Studio users (pulls latest official release from workkmnot-2001).
.DESCRIPTION
    Fetches the latest commits from origin/main via fast-forward pull, detects whether
    requirements.txt changed, reinstalls updated Global Skills & scripts cleanly,
    and prints the version transition.
#>
param(
    [switch]$WithCuda
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $RepoRoot

$OldVer = if (Test-Path "VERSION") { (Get-Content "VERSION" -Raw).Trim() } else { "unknown" }
$OldReqHash = if (Test-Path "requirements.txt") { (Get-FileHash "requirements.txt" -Algorithm SHA256).Hash } else { "" }

Write-Host "=== Updating AI Video Studio (Current: v$OldVer) ===" -ForegroundColor Cyan
git pull --ff-only origin main
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: git pull failed. Ensure you have no uncommitted local edits inside the repo." -ForegroundColor Red
    exit $LASTEXITCODE
}

$NewVer = if (Test-Path "VERSION") { (Get-Content "VERSION" -Raw).Trim() } else { "unknown" }
$NewReqHash = if (Test-Path "requirements.txt") { (Get-FileHash "requirements.txt" -Algorithm SHA256).Hash } else { "" }

if ($OldReqHash -ne $NewReqHash) {
    Write-Host "Detected changes in requirements.txt -> updating Python dependencies..." -ForegroundColor Yellow
    if ($WithCuda) {
        & (Join-Path $RepoRoot "install.ps1") -SkipPath -WithCuda
    } else {
        & (Join-Path $RepoRoot "install.ps1") -SkipPath
    }
} else {
    Write-Host "No dependency changes -> fast-updating skills & scripts..." -ForegroundColor Green
    & (Join-Path $RepoRoot "install.ps1") -SkipVenv -SkipPath
}

Write-Host "`nUpdated: v$OldVer -> v$NewVer (personal memory/ and media_library/ preserved)" -ForegroundColor Green
Write-Host "Run .\doctor.ps1 anytime to verify your environment." -ForegroundColor Cyan
