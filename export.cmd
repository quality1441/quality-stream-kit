@echo off
cd /d "%~dp0"
py -3 "%~dp0kit_export.py" kit %* 2>nul
if errorlevel 1 python "%~dp0kit_export.py" kit %*
if errorlevel 1 (
  echo Could not export the kit. Install Python 3 and try again.
  pause
  exit /b 1
)
pause
