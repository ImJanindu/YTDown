<#
.SYNOPSIS
    Builds the standalone native Windows desktop executable (dist\YTDown.exe).
.PARAMETER BundleFFmpeg
    Optional switch to copy installed ffmpeg.exe and ffprobe.exe into dist\bin\ alongside YTDown.exe
    for portable distribution to machines without FFmpeg installed.
#>

param(
    [switch]$BundleFFmpeg
)

$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendPython = Join-Path $RootDir "backend\.venv\Scripts\python.exe"
$FrontendDir = Join-Path $RootDir "frontend"
$SpecFile = Join-Path $RootDir "desktop\YTDown.spec"
$DistDir = Join-Path $RootDir "dist"
$BuildDir = Join-Path $RootDir "build"

if (-not (Test-Path $BackendPython)) {
    Write-Error "Python virtual environment not found at $BackendPython. Run setup steps in README.md first."
    exit 1
}

Write-Host "[1/4] Verifying desktop packaging dependencies..." -ForegroundColor Cyan
& $BackendPython -c "import webview, PyInstaller, PIL" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Installing desktop requirements..." -ForegroundColor Yellow
    & $BackendPython -m pip install -r (Join-Path $RootDir "desktop\requirements.txt")
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

Write-Host "[2/4] Generating Windows application icon..." -ForegroundColor Cyan
& $BackendPython (Join-Path $RootDir "desktop\generate_icon.py")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "[3/4] Building React + Tailwind production frontend bundle..." -ForegroundColor Cyan
Push-Location $FrontendDir
try {
    npm run build
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
finally {
    Pop-Location
}

Write-Host "[4/4] Packaging standalone Windows executable (YTDown.exe)..." -ForegroundColor Cyan
& $BackendPython -m PyInstaller --noconfirm --clean --distpath $DistDir --workpath $BuildDir $SpecFile
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

if ($BundleFFmpeg) {
    $ffmpegDir = & $BackendPython -c "import sys; sys.path.insert(0, 'backend'); from app.config import find_ffmpeg_dir; print(find_ffmpeg_dir() or '')"
    if ($ffmpegDir -and (Test-Path $ffmpegDir)) {
        $targetBin = Join-Path $DistDir "bin"
        New-Item -ItemType Directory -Path $targetBin -Force | Out-Null
        foreach ($exeName in @("ffmpeg.exe", "ffprobe.exe")) {
            $src = Join-Path $ffmpegDir $exeName
            if (Test-Path $src) {
                Copy-Item $src (Join-Path $targetBin $exeName) -Force
            }
        }
        Write-Host "Bundled FFmpeg binaries into $targetBin" -ForegroundColor Green
    }
    else {
        Write-Warning "FFmpeg was not detected on this system; skipping -BundleFFmpeg."
    }
}

$ExePath = Join-Path $DistDir "YTDown.exe"
if (Test-Path $ExePath) {
    $sizeMB = [math]::Round((Get-Item $ExePath).Length / 1MB, 2)
    Write-Host ""
    Write-Host "Build succeeded!" -ForegroundColor Green
    Write-Host "  Executable : $ExePath ($sizeMB MB)" -ForegroundColor White
    Write-Host "  Config Dir : $HOME\YTDown\config.json" -ForegroundColor DarkGray
}
else {
    Write-Error "Build completed without producing $ExePath."
    exit 1
}

