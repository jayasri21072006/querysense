@echo off
echo ========================================================
echo Killing old server...
echo ========================================================
taskkill /F /IM python.exe /FI "WINDOWTITLE eq *uvicorn*" 2>nul
taskkill /F /IM python.exe 2>nul

echo.
echo ========================================================
echo Running QuerySense Test Suite...
echo ========================================================
.venv\Scripts\python.exe scratch\run_query_tests.py

echo.
echo ========================================================
echo Restarting the server for you...
echo ========================================================
start run.bat

echo.
echo Done! Please close this window.
pause
