@echo off
echo ===================================================
echo QuerySense Single-Port Launcher (Port 8001)
echo ===================================================
echo.

rem Check which virtual environment folder exists and use it
if exist "venv\Scripts\python.exe" (
    set "VENV_DIR=venv"
    goto check_dependencies
)
if exist ".venv\Scripts\python.exe" (
    set "VENV_DIR=.venv"
    goto check_dependencies
)

echo [INFO] Creating virtual environment (.venv)...
python -m venv .venv
set "VENV_DIR=.venv"
if errorlevel 1 goto venv_error

:check_dependencies
echo [INFO] Verifying dependencies inside %VENV_DIR%...
"%VENV_DIR%\Scripts\python.exe" -c "import uvicorn" 2>nul
if errorlevel 1 goto install_dependencies
goto run_app

:install_dependencies
echo [INFO] Installing/updating dependencies inside %VENV_DIR%...
"%VENV_DIR%\Scripts\pip.exe" install -r requirements.txt
if errorlevel 1 goto pip_error
goto run_app

:run_app
echo [SUCCESS] Virtual environment and dependencies verified!
echo.
echo Starting FastAPI application (serving both Backend and Frontend)...
echo Open your browser and go to: http://127.0.0.1:8001
echo.
start http://127.0.0.1:8001
"%VENV_DIR%\Scripts\python.exe" -m uvicorn main:app --host 127.0.0.1 --port 8001
if errorlevel 1 goto run_error
exit /b 0

:venv_error
echo [ERROR] Failed to create virtual environment. Ensure Python is installed and in your PATH.
pause
exit /b 1

:pip_error
echo [ERROR] Failed to install dependencies.
pause
exit /b 1

:run_error
echo.
echo [ERROR] Application failed to start.
pause
exit /b 1

