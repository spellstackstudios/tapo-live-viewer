@echo off
title Build TAPO Live Viewer EXE
echo Building standalone desktop EXE...
echo This can take several minutes.
echo.

if not exist "venv\" (
    python -m venv venv
)
call venv\Scripts\activate.bat
pip install -r requirements.txt pyinstaller -q --disable-pip-version-check

pyinstaller --onefile --noconsole --name "TAPO-Live-Viewer" ^
  --add-data "templates;templates" ^
  --add-data "VERSION;." ^
  --hidden-import=pyvirtualcam ^
  --hidden-import=flask_sock ^
  --hidden-import=webview ^
  desktop.py

echo.
echo Done! EXE is in dist\TAPO-Live-Viewer.exe
echo Copy it anywhere and double-click to run.
pause
