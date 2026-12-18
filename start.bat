@echo off
title TAPO Live Viewer
color 0A
echo ========================================
echo   TAPO Live Viewer - Starting...
echo ========================================
echo.

cd /d "%~dp0"

:: Kill any existing viewer on port 5000
echo Stopping any running viewer...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :5000 ^| findstr LISTENING') do (
    echo Killing PID %%a
    taskkill /F /PID %%a >nul 2>&1
)

:: Also kill any python app.py processes in this folder
for /f "tokens=2" %%a in ('tasklist /FI "IMAGENAME eq python.exe" /FO LIST ^| findstr PID') do (
    wmic process where "ProcessId=%%a and CommandLine like '%%app.py%%'" get ProcessId 2>nul | findstr %%a >nul && (
        echo Killing python app.py PID %%a
        taskkill /F /PID %%a >nul 2>&1
    )
)

:: Auto-update
echo Checking for updates...
git pull --quiet 2>nul
if errorlevel 1 (
    echo Update check skipped or failed. Continuing with local version.
) else (
    echo Up to date.
)

python --version >nul 2>&1
if errorlevel 1 (
    echo Python not found. Please install Python from https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during install.
    pause
    exit /b 1
)

if not exist "venv\" (
    echo Creating virtual environment...
    python -m venv venv
)

call venv\Scripts\activate.bat

python -m pip install --upgrade pip -q >nul 2>&1
pip install -r requirements.txt -q --disable-pip-version-check >nul 2>&1

echo.
echo Starting TAPO Live Viewer...
echo Opening browser to http://localhost:5000
echo.
echo Press Ctrl+C to stop.
echo.

start "" "http://localhost:5000"
python app.py

pause
