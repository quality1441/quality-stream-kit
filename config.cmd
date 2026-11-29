@echo off
cd /d "%~dp0"
py -3 "%~dp0config_gui.py" 2>nul
if errorlevel 1 python "%~dp0config_gui.py"
if errorlevel 1 (
  echo Could not start the config GUI. Install Python 3 and try again.
  pause
  exit /b 1
)
