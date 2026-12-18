@echo off
title TAPO Live Viewer
color 0A
echo ========================================
echo   TAPO Live Viewer - Starting...
echo ========================================
echo.

cd /d "%~dp0"

:: Check for Python
python --version >nul 2>&1
if errorlevel 1 (
    echo Python not found. Please install Python from https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during install.
    pause
    exit /b 1
)

:: Create venv if needed
if not exist "venv\" (
    echo Creating virtual environment...
    python -m venv venv
)

call venv\Scripts\activate.bat

:: Quiet install — suppress pip notices
python -m pip install --upgrade pip -q >nul 2>&1
pip install -r requirements.txt -q --disable-pip-version-check >nul 2>&1

echo.
echo Starting TAPO Live Viewer...
echo Open your browser to: http://localhost:5000
echo.
echo Press Ctrl+C to stop.
echo.

python app.py

pause
