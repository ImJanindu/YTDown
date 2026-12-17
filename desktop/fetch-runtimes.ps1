<#
.SYNOPSIS
    Downloads and caches compact portable Windows x64 runtimes (FFmpeg essentials + Deno)
    into build\portable-bin\ and copies them to dist\bin\ for a 100% zero-dependency installer.
#>

param(
    [string]$CacheDir = (Join-Path (Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)) "build\portable-bin"),
    [string]$OutputDir = (Join-Path (Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)) "dist\bin"),
    [switch]$ForceRefresh
)

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

New-Item -ItemType Directory -Path $CacheDir -Force | Out-Null
New-Item -ItemType Directory -Path $OutputDir -Force | Out-Null

$CachedFfmpeg = Join-Path $CacheDir "ffmpeg.exe"
$CachedFfprobe = Join-Path $CacheDir "ffprobe.exe"
$CachedDeno = Join-Path $CacheDir "deno.exe"

function Download-File {
    param([string]$Url, [string]$Dest)
    Write-Host "  Downloading $Url..." -ForegroundColor DarkGray
    $prevProgress = $ProgressPreference
    $ProgressPreference = "SilentlyContinue"
    try {
        Invoke-WebRequest -Uri $Url -OutFile $Dest -UseBasicParsing
    }
    finally {
        $ProgressPreference = $prevProgress
    }
}

# 1. Compact FFmpeg + FFprobe (official Gyan.dev essentials release)
if ($ForceRefresh -or -not (Test-Path $CachedFfmpeg) -or -not (Test-Path $CachedFfprobe)) {
    Write-Host "[Runtimes] Fetching FFmpeg essentials (Windows x64)..." -ForegroundColor Cyan
    $ffmpegZip = Join-Path $CacheDir "ffmpeg-essentials.zip"
    $ffmpegExtract = Join-Path $CacheDir "ffmpeg-extract"
    if (Test-Path $ffmpegExtract) { Remove-Item -Recurse -Force $ffmpegExtract }

    Download-File -Url "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip" -Dest $ffmpegZip
    Expand-Archive -Path $ffmpegZip -DestinationPath $ffmpegExtract -Force

    $foundFfmpeg = Get-ChildItem -Path $ffmpegExtract -Recurse -Filter "ffmpeg.exe" | Select-Object -First 1
    $foundFfprobe = Get-ChildItem -Path $ffmpegExtract -Recurse -Filter "ffprobe.exe" | Select-Object -First 1
    if (-not $foundFfmpeg -or -not $foundFfprobe) {
        throw "Could not locate ffmpeg.exe / ffprobe.exe inside downloaded archive."
    }

    Copy-Item $foundFfmpeg.FullName $CachedFfmpeg -Force
    Copy-Item $foundFfprobe.FullName $CachedFfprobe -Force
    Remove-Item -Recurse -Force $ffmpegExtract -ErrorAction SilentlyContinue
    Remove-Item -Force $ffmpegZip -ErrorAction SilentlyContinue
}
else {
    Write-Host "[Runtimes] Using cached FFmpeg essentials in $CacheDir" -ForegroundColor DarkGray
}

# 2. Portable Deno JS runtime (yt-dlp default EJS challenge solver runtime)
if ($ForceRefresh -or -not (Test-Path $CachedDeno)) {
    Write-Host "[Runtimes] Fetching Deno JS runtime (Windows x64)..." -ForegroundColor Cyan
    $denoZip = Join-Path $CacheDir "deno-win64.zip"
    $denoExtract = Join-Path $CacheDir "deno-extract"
    if (Test-Path $denoExtract) { Remove-Item -Recurse -Force $denoExtract }

    Download-File -Url "https://github.com/denoland/deno/releases/latest/download/deno-x86_64-pc-windows-msvc.zip" -Dest $denoZip
    Expand-Archive -Path $denoZip -DestinationPath $denoExtract -Force

    $foundDeno = Get-ChildItem -Path $denoExtract -Recurse -Filter "deno.exe" | Select-Object -First 1
    if (-not $foundDeno) {
        throw "Could not locate deno.exe inside downloaded archive."
    }

    Copy-Item $foundDeno.FullName $CachedDeno -Force
    Remove-Item -Recurse -Force $denoExtract -ErrorAction SilentlyContinue
    Remove-Item -Force $denoZip -ErrorAction SilentlyContinue
}
else {
    Write-Host "[Runtimes] Using cached Deno runtime in $CacheDir" -ForegroundColor DarkGray
}

# Copy verified binaries to dist\bin\
foreach ($binName in @("ffmpeg.exe", "ffprobe.exe", "deno.exe")) {
    Copy-Item (Join-Path $CacheDir $binName) (Join-Path $OutputDir $binName) -Force
}

# Smoke-test every bundled binary
$ffVer = (& (Join-Path $OutputDir "ffmpeg.exe") -version | Select-Object -First 1)
$fpVer = (& (Join-Path $OutputDir "ffprobe.exe") -version | Select-Object -First 1)
$dnVer = (& (Join-Path $OutputDir "deno.exe") --version | Select-Object -First 1)

Write-Host "[Runtimes] Ready in $OutputDir" -ForegroundColor Green
Write-Host "  $ffVer" -ForegroundColor DarkGray
Write-Host "  $fpVer" -ForegroundColor DarkGray
Write-Host "  $dnVer" -ForegroundColor DarkGray
Get-ChildItem $OutputDir | ForEach-Object {
    $mb = [math]::Round($_.Length / 1MB, 2)
    Write-Host "  - $($_.Name): $mb MB" -ForegroundColor White
}

