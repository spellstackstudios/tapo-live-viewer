@echo off
echo Building TAPO Live Viewer installer...
echo.
echo Step 1: Build the EXE
call build-exe.bat

echo.
echo Step 2: Build the installer (requires Inno Setup)
where iscc >nul 2>&1
if errorlevel 1 (
    echo Inno Setup not found.
    echo Download from: https://jrsoftware.org/isdl.php
    echo Then run: iscc installer.iss
    pause
    exit /b 1
)

iscc installer.iss
echo.
echo Installer created: Output\TAPO-Live-Viewer-Setup.exe
echo Users download this, run it, and get a desktop shortcut.
pause
