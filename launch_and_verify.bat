@echo off
echo ============================================
echo  QuerySense - SQLiteCloud Connection Test
echo ============================================
cd /d "%~dp0"

echo.
echo [1/3] Testing SQLiteCloud connection...
.venv\Scripts\python.exe -c "import sqlitecloud; conn = sqlitecloud.connect('sqlitecloud://<YOUR-HOST>:<PORT>/<DATABASE>?apikey=<YOUR_API_KEY>'); c = conn.cursor(); c.execute('SELECT sqlite_version()'); ver = c.fetchone(); print('SUCCESS - SQLiteCloud connected! SQLite version:', ver[0]); c.execute(\"SELECT name FROM sqlite_master WHERE type='table'\"); tables = c.fetchall(); print('Tables found:', [t[0] for t in tables]); conn.close()"

if %ERRORLEVEL% NEQ 0 (
    echo FAILED - SQLiteCloud connection error!
    pause
    exit /b 1
)

echo.
echo [2/3] SQLiteCloud connection VERIFIED!
echo.
echo [3/3] Starting QuerySense server on http://127.0.0.1:8001 ...
echo Press Ctrl+C to stop the server.
echo.
start "" "http://127.0.0.1:8001/docs"
.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8001 --reload

pause
