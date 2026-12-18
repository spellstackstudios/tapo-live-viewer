@echo off
title Build TAPO Live Viewer EXE
echo Building standalone EXE (this can take a few minutes)...
echo.

call venv\Scripts\activate.bat 2>nul
if errorlevel 1 (
    python -m venv venv
    call venv\Scripts\activate.bat
    pip install -r requirements.txt pyinstaller -q
) else (
    pip install pyinstaller -q
)

pyinstaller --onefile --name "TAPO-Live-Viewer" --add-data "templates;templates" --hidden-import=pyvirtualcam app.py

echo.
echo Done! EXE is in the dist\ folder.
echo You can copy TAPO-Live-Viewer.exe anywhere and run it.
pause
