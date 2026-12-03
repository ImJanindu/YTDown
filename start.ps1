<#
.SYNOPSIS
    Launches YTDown backend (FastAPI) and frontend (Vite) for local development.
#>

$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendPython = Join-Path $RootDir "backend\.venv\Scripts\python.exe"
$FrontendDir = Join-Path $RootDir "frontend"

if (-not (Test-Path $BackendPython)) {
    Write-Error "Backend virtual environment not found at $BackendPython. Please run setup instructions in README.md."
    exit 1
}

Write-Host "Starting YTDown..." -ForegroundColor Cyan
Write-Host "  Backend API : http://127.0.0.1:8000" -ForegroundColor DarkGray
Write-Host "  Web App UI  : http://localhost:5173" -ForegroundColor Green

$backendJob = Start-Process -FilePath $BackendPython `
    -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000", "--reload" `
    -WorkingDirectory (Join-Path $RootDir "backend") `
    -PassThru

try {
    Push-Location $FrontendDir
    npm run dev
}
finally {
    Pop-Location
    if ($backendJob -and -not $backendJob.HasExited) {
        Write-Host "Stopping YTDown backend..." -ForegroundColor Yellow
        Stop-Process -Id $backendJob.Id -Force -ErrorAction SilentlyContinue
    }
}

