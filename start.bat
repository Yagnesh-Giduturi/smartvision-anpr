@echo off
setlocal
cd /d "%~dp0"
if not exist "backend\.venv\Scripts\python.exe" (echo Run setup.bat first.& exit /b 1)
where npm >nul 2>&1
if errorlevel 1 if not exist ".tools\node-v24.22.1-win-x64\npm.cmd" (echo npm was not found on PATH.& exit /b 1)
if not exist "frontend\node_modules" (echo Frontend dependencies missing. Run setup.bat first.& exit /b 1)
if not exist logs mkdir logs
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\start.ps1"
