@echo off
echo ===================================================
echo QuerySense GitHub Pusher
echo ===================================================
echo.

:: Check if git is installed
where git >nul 2>nul
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Git is not installed or not in your PATH.
    echo Please install Git from https://git-scm.com/ and try again.
    pause
    exit /b 1
)

:: Initialize git if needed
if not exist ".git" (
    echo [INFO] Initializing Git repository...
    git init
)

:: Ensure we are on branch 'main'
git branch -M main

:: Configure git remote
echo [INFO] Setting remote origin...
git remote remove origin >nul 2>nul
git remote add origin https://github.com/jayasri21072006/querysense.git

:: Add and commit files
echo [INFO] Staging files...
git add .

echo [INFO] Committing files...
git commit -m "Initial commit of QuerySense"

echo.
echo ===================================================
echo IMPORTANT: Please make sure you have created a repository
echo named 'querysense' on your GitHub account before continuing.
echo URL: https://github.com/new
echo ===================================================
echo.
pause

echo [INFO] Pushing code to GitHub...
echo (A login window may appear. Sign in to your GitHub account to complete the push.)
git push -u origin main

if %ERRORLEVEL% eq 0 (
    echo.
    echo [SUCCESS] Code successfully pushed to https://github.com/jayasri21072006/querysense
) else (
    echo.
    echo [ERROR] Failed to push code to GitHub. Please check if the repository exists on GitHub and that you are logged in.
)

pause
