@echo off
title Quantum Drift Detection System Launcher
echo =====================================================================
echo   Hybrid Quantum-Classical Concept Drift Detection Framework
echo   Siddaganga Institute of Technology - Department of CSE
echo =====================================================================
echo.

set "PROJECT_ROOT=%~dp0"
set "PYTHONPATH=%PROJECT_ROOT%venv\Lib\site-packages;%PROJECT_ROOT%"

echo [1/2] Starting FastAPI Backend (Port 8000) and Target Flask App (Port 8001)...
start "Quantum Drift Backend (Port 8000)" cmd /k "cd /d %PROJECT_ROOT% && set PYTHONPATH=%PROJECT_ROOT%venv\Lib\site-packages;%PROJECT_ROOT% && python -m uvicorn backend.app.main:app --port 8000 --reload"

echo Waiting 3 seconds for Backend to initialize...
timeout /t 3 /nobreak >nul

echo [2/2] Starting React Frontend Dashboard (Port 3000)...
start "Quantum Drift Frontend (Port 3000)" cmd /k "cd /d %PROJECT_ROOT%frontend && npm run dev"

echo.
echo =====================================================================
echo   Both services are launching in separate windows!
echo   - React Dashboard:     http://localhost:3000/
echo   - Backend Swagger API: http://localhost:8000/docs
echo   - Target Flask App:    http://localhost:8001/
echo =====================================================================
echo Opening browser in 2 seconds...
timeout /t 2 /nobreak >nul
start http://localhost:3000/
