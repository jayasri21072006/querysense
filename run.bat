@echo off
echo ===================================================
echo QuerySense Simple Launcher (Port 8001)
echo ===================================================
echo.
echo Starting FastAPI application (serving both Backend and Frontend)...
echo.
echo [IMPORTANT] If this hangs or gets stuck:
echo 1. Pause OneDrive syncing (Gear icon in OneDrive taskbar -> Pause).
echo 2. Press Ctrl+C in this terminal, then run run.bat again.
echo.
echo Open your browser and go to: http://127.0.0.1:8001
echo.
.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8001
if errorlevel 1 (
    echo.
    echo [ERROR] Application failed to start.
    pause
)
