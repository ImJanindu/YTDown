<#
.SYNOPSIS
    Builds the 100% Zero-Dependency Windows Setup Installer (dist\installer\YTDown-Setup-1.0.0.exe)
    bundling YTDown.exe + FFmpeg essentials + FFprobe + Deno JS runtime using Inno Setup 6.
.PARAMETER RebuildExe
    Rebuilds dist\YTDown.exe before compiling the installer even if it already exists.
.PARAMETER Lite
    Builds a lightweight installer without bundled FFmpeg/Deno (requires system FFmpeg & Node/Deno).
.PARAMETER RefreshRuntimes
    Re-downloads the latest portable FFmpeg essentials and Deno binaries instead of using cache.
#>

param(
    [switch]$RebuildExe,
    [switch]$Lite,
    [switch]$RefreshRuntimes
)

$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ExePath = Join-Path $RootDir "dist\YTDown.exe"
$IssPath = Join-Path $RootDir "installer\YTDown.iss"

function Find-Iscc {
    $cmd = Get-Command "ISCC.exe" -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }

    $candidates = @(
        "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
        "C:\Program Files\Inno Setup 6\ISCC.exe",
        "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
    )
    foreach ($candidate in $candidates) {
        if (Test-Path $candidate) { return $candidate }
    }
    return $null
}

$IsccPath = Find-Iscc
if (-not $IsccPath) {
    Write-Error "Inno Setup 6 (ISCC.exe) was not found. Install it via: winget install --id JRSoftware.InnoSetup -e"
    exit 1
}

if ($RebuildExe -or -not (Test-Path $ExePath)) {
    Write-Host "[1/3] Building YTDown.exe..." -ForegroundColor Cyan
    & (Join-Path $RootDir "build-exe.ps1")
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
else {
    Write-Host "[1/3] Using existing $ExePath (pass -RebuildExe to rebuild)..." -ForegroundColor DarkGray
}

$isccArgs = @()
if ($Lite) {
    Write-Host "[2/3] Lite mode selected: skipping bundled FFmpeg/Deno runtimes." -ForegroundColor Yellow
    $isccArgs += "/DLiteBuild"
}
else {
    Write-Host "[2/3] Preparing bundled runtimes (FFmpeg essentials + FFprobe + Deno)..." -ForegroundColor Cyan
    $fetchArgs = @{}
    if ($RefreshRuntimes) { $fetchArgs["ForceRefresh"] = $true }
    & (Join-Path $RootDir "desktop\fetch-runtimes.ps1") @fetchArgs
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

Write-Host "[3/3] Compiling Windows Setup Installer with Inno Setup 6..." -ForegroundColor Cyan
$isccArgs += $IssPath
& $IsccPath @isccArgs
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$pattern = if ($Lite) { "YTDown-Setup-*-Lite.exe" } else { "YTDown-Setup-*.exe" }
$InstallerExe = Get-ChildItem (Join-Path $RootDir "dist\installer\$pattern") |
    Where-Object { $Lite -or $_.Name -notlike "*-Lite.exe" } |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1

if ($InstallerExe) {
    $sizeMB = [math]::Round($InstallerExe.Length / 1MB, 2)
    Write-Host ""
    Write-Host "Installer build succeeded!" -ForegroundColor Green
    Write-Host "  Setup File : $($InstallerExe.FullName) ($sizeMB MB)" -ForegroundColor White
    if (-not $Lite) {
        Write-Host "  Included   : YTDown.exe + FFmpeg + FFprobe + Deno (100% Zero-Dependency)" -ForegroundColor Cyan
    }
}
else {
    Write-Error "Inno Setup finished without producing a setup executable."
    exit 1
}
