@echo off
echo Bumping version...
python version.py %1
echo New version:
type VERSION
echo.
echo Remember to update CHANGELOG.md if needed.
