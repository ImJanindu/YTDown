<#
.SYNOPSIS
    Builds the Windows Setup Installer (dist\installer\YTDown-Setup-1.0.0.exe) using Inno Setup 6.
.PARAMETER RebuildExe
    Rebuilds dist\YTDown.exe before compiling the installer even if it already exists.
.PARAMETER BundleFFmpeg
    Includes FFmpeg binaries alongside YTDown.exe inside the installer (larger file size).
#>

param(
    [switch]$RebuildExe,
    [switch]$BundleFFmpeg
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

if ($RebuildExe -or -not (Test-Path $ExePath) -or ($BundleFFmpeg -and -not (Test-Path (Join-Path $RootDir "dist\bin\ffmpeg.exe")))) {
    Write-Host "[1/2] Building YTDown.exe..." -ForegroundColor Cyan
    $buildArgs = @{}
    if ($BundleFFmpeg) { $buildArgs["BundleFFmpeg"] = $true }
    & (Join-Path $RootDir "build-exe.ps1") @buildArgs
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
else {
    Write-Host "[1/2] Using existing $ExePath (pass -RebuildExe to rebuild)..." -ForegroundColor DarkGray
}

Write-Host "[2/2] Compiling Windows Setup Installer with Inno Setup 6..." -ForegroundColor Cyan
& $IsccPath $IssPath
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$InstallerExe = Get-ChildItem (Join-Path $RootDir "dist\installer\YTDown-Setup-*.exe") | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if ($InstallerExe) {
    $sizeMB = [math]::Round($InstallerExe.Length / 1MB, 2)
    Write-Host ""
    Write-Host "Installer build succeeded!" -ForegroundColor Green
    Write-Host "  Setup File : $($InstallerExe.FullName) ($sizeMB MB)" -ForegroundColor White
}
else {
    Write-Error "Inno Setup finished without producing a setup executable."
    exit 1
}

