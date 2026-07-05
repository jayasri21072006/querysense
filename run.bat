@echo off
echo ===================================================
echo QuerySense Single-Port Launcher (Port 8001)
echo ===================================================
echo.

:: Check if virtual environment exists
if not exist ".venv\Scripts\python.exe" (
    echo [INFO] Creating virtual environment (.venv)...
    python -m venv .venv
)
if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Failed to create virtual environment. Ensure Python is installed and in your PATH.
    pause
    exit /b 1
)

:: Check if uvicorn is installed in the .venv
".venv\Scripts\python.exe" -c "import uvicorn" 2>nul
if %ERRORLEVEL% neq 0 (
    echo [INFO] uvicorn not found in .venv. Installing dependencies inside .venv...
    ".venv\Scripts\pip.exe" install -r requirements.txt
)

:: Re-verify uvicorn is installed
".venv\Scripts\python.exe" -c "import uvicorn" 2>nul
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Failed to install or verify dependencies.
    pause
    exit /b 1
)

echo.
echo [SUCCESS] Virtual environment verified and dependencies are ready!
echo.
echo Starting FastAPI application (serving both Backend and Frontend)...
echo Open your browser and go to: http://127.0.0.1:8001
echo.
start http://127.0.0.1:8001
".venv\Scripts\python.exe" -m uvicorn main:app --host 127.0.0.1 --port 8001
if %ERRORLEVEL% neq 0 (
    echo.
    echo [ERROR] Application failed to start.
    pause
)
