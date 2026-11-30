@echo off
cd /d "%~dp0"
py -3 "%~dp0kit_export.py" backup %* 2>nul
if errorlevel 1 python "%~dp0kit_export.py" backup %*
if errorlevel 1 (
  echo Could not create the backup. Install Python 3 and try again.
  pause
  exit /b 1
)
pause
