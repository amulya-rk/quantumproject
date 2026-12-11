# Quantum Drift Detection System Launcher (PowerShell)
Write-Host "=====================================================================" -ForegroundColor Cyan
Write-Host "  Hybrid Quantum-Classical Concept Drift Detection Framework" -ForegroundColor White
Write-Host "  Siddaganga Institute of Technology - Department of CSE" -ForegroundColor Yellow
Write-Host "=====================================================================" -ForegroundColor Cyan
Write-Host ""

$baseDir = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "[1/2] Starting Backend (FastAPI :8000 + Flask Target App :8001)..." -ForegroundColor Green
$cmdBackend = "Set-Location '$baseDir'; `$env:PYTHONPATH = '$baseDir\venv\Lib\site-packages;$baseDir'; python -m uvicorn backend.app.main:app --port 8000 --reload"
Start-Process powershell -ArgumentList "-NoExit", "-Command", $cmdBackend

Start-Sleep -Seconds 3

Write-Host "[2/2] Starting Frontend Dashboard (Vite :3000)..." -ForegroundColor Green
$cmdFrontend = "Set-Location '$baseDir\frontend'; npm run dev"
Start-Process powershell -ArgumentList "-NoExit", "-Command", $cmdFrontend

Write-Host ""
Write-Host "Services started successfully!" -ForegroundColor Green
Write-Host "- React UI:      http://localhost:3000/" -ForegroundColor Cyan
Write-Host "- FastAPI Docs:  http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host "- Target App:    http://localhost:8001/" -ForegroundColor Cyan
Write-Host "=====================================================================" -ForegroundColor Cyan

Start-Sleep -Seconds 2
Start-Process "http://localhost:3000/"
