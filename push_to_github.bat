@echo off
echo ===================================================
echo QuerySense GitHub Pusher
echo Target Repository: https://github.com/jayasri21072006/querysense
echo ===================================================
echo.

where git >nul 2>nul
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Git is not installed or not found in PATH.
    echo Please install Git from https://git-scm.com/
    pause
    exit /b 1
)

if not exist ".git" (
    echo [INFO] Initializing Git repository...
    git init
)

echo [INFO] Setting branch to main...
git branch -M main

echo [INFO] Configuring remote origin...
git remote remove origin >nul 2>nul
git remote add origin https://github.com/jayasri21072006/querysense.git

echo [INFO] Staging project files...
git add .

echo [INFO] Creating commit...
git commit -m "Initial commit: QuerySense AI Database Observability & Self-Healing Platform"

echo [INFO] Pushing to GitHub (origin main)...
git push -u origin main

if %ERRORLEVEL% == 0 (
    echo.
    echo ===================================================
    echo [SUCCESS] Code successfully pushed to GitHub!
    echo URL: https://github.com/jayasri21072006/querysense
    echo ===================================================
) else (
    echo.
    echo ===================================================
    echo [NOTICE] If authentication failed or repository does not exist:
    echo 1. Ensure the repo exists at https://github.com/new (Name: querysense)
    echo 2. Run: git push -u origin main
    echo ===================================================
)

pause

