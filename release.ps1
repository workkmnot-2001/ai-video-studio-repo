<#
.SYNOPSIS
    Owner-only release & sync tool for workkmnot-2001.
.DESCRIPTION
    Syncs live Global Skills and studio Python scripts from the maintainer's workstation
    into this repository, strips machine-specific user paths (%USERPROFILE%), runs privacy
    and syntax gates (Python py_compile + PowerShell AST), bumps VERSION, tags v<NewVersion>,
    and pushes to GitHub (unless -DryRun is specified).
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$NewVersion,
    [Parameter(Mandatory = $true)]
    [string]$Message,
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$SkillsSrc = Join-Path $env:USERPROFILE ".gemini\config\skills"
$ScriptsSrc = Join-Path $env:USERPROFILE ".gemini\antigravity\scratch\video-studio\scripts"
$VenvPy = Join-Path $env:USERPROFILE ".gemini\antigravity\scratch\video-studio\.venv\Scripts\python.exe"

Write-Host "=== AI Video Studio Maintainer Release (v$NewVersion) ===" -ForegroundColor Cyan

# 1. Sync Global Skills (+ optional references/*.md) back into repo & sanitize local user profile path
$managedSkills = @("ai-video-studio", "hybrid-creator-capcut", "media-research", "ffmpeg-audio-cut", "motion-graphics-router")
foreach ($sn in $managedSkills) {
    $srcDir = Join-Path $SkillsSrc $sn
    $dstDir = Join-Path $RepoRoot "skills\$sn"
    New-Item -ItemType Directory -Force -Path $dstDir | Out-Null
    $mdFiles = Get-ChildItem -Path $srcDir -Filter "*.md" -Recurse -File
    foreach ($mf in $mdFiles) {
        $rel = $mf.FullName.Substring($srcDir.Length).TrimStart("\")
        $dstFile = Join-Path $dstDir $rel
        $dstParent = Split-Path -Parent $dstFile
        New-Item -ItemType Directory -Force -Path $dstParent | Out-Null
        $txt = Get-Content $mf.FullName -Raw -Encoding UTF8
        $txt = $txt.Replace($env:USERPROFILE + "\", "%USERPROFILE%\")
        [System.IO.File]::WriteAllText($dstFile, $txt, [System.Text.UTF8Encoding]::new($false))
    }
    Write-Host "  [Sync Skill]  $sn ($($mdFiles.Count) md file(s))"
}

# 2. Sync Python scripts back into repo
Get-ChildItem $ScriptsSrc -Filter "*.py" | ForEach-Object {
    $dst = Join-Path $RepoRoot ("scripts\" + $_.Name)
    Copy-Item $_.FullName -Destination $dst -Force
    Write-Host "  [Sync Script] $($_.Name)"
}

# 3. Update VERSION
[System.IO.File]::WriteAllText((Join-Path $RepoRoot "VERSION"), ($NewVersion.Trim() + "`n"), [System.Text.UTF8Encoding]::new($false))

# 4. Privacy & secret scan
$userLeaf = Split-Path -Leaf $env:USERPROFILE
$pattern = [regex]::Escape($userLeaf) + "|sk-[A-Za-z0-9]{20,}|AIza[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}"
$leaks = Get-ChildItem -Path $RepoRoot -Recurse -File |
    Where-Object { $_.FullName -notmatch "\\\.git\\|\\__pycache__\\" } |
    Select-String -Pattern $pattern
if ($leaks) {
    Write-Host "ERROR: Privacy/secret scan found blocked pattern(s):" -ForegroundColor Red
    $leaks | Select-Object Filename, LineNumber, Line | Format-Table -AutoSize
    exit 1
}
Write-Host "  [Audit]       Privacy & secret scan PASSED (0 leaks)" -ForegroundColor Green

# 5. Python syntax check
$pyExe = if (Test-Path $VenvPy) { $VenvPy } else { "python" }
Get-ChildItem (Join-Path $RepoRoot "scripts\*.py") | ForEach-Object {
    & $pyExe -m py_compile $_.FullName
    if ($LASTEXITCODE -ne 0) { throw "Python syntax error in $($_.Name)" }
}
Write-Host "  [Audit]       Python py_compile PASSED" -ForegroundColor Green

# 6. PowerShell AST check
Get-ChildItem (Join-Path $RepoRoot "*.ps1") | ForEach-Object {
    $tokens = $null
    $errs = $null
    [System.Management.Automation.Language.Parser]::ParseFile($_.FullName, [ref]$tokens, [ref]$errs) | Out-Null
    if ($errs -and $errs.Count -gt 0) { throw "PowerShell parse error in $($_.Name)" }
}
Write-Host "  [Audit]       PowerShell AST parse PASSED" -ForegroundColor Green

if ($DryRun) {
    Write-Host "`n[DryRun] All checks passed. Skipping git commit/tag/push." -ForegroundColor Yellow
    exit 0
}

Set-Location $RepoRoot
git add -A
git commit -m "release(v$NewVersion): $Message"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
git tag -a "v$NewVersion" -m "v${NewVersion}: $Message"
git push origin main --tags
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "`nReleased v$NewVersion to GitHub successfully!" -ForegroundColor Green
