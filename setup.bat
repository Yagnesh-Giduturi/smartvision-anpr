@echo off
setlocal
cd /d "%~dp0"
echo [SmartVision] Checking Python 3.11 and Node/npm...
where python >nul 2>&1 || (echo ERROR: Python was not found on PATH.& exit /b 1)
python -c "import sys; print('Python',sys.version.split()[0]); sys.exit(0 if sys.version_info >= (3,10) else 1)" || (echo ERROR: Install Python 3.10 or newer.& exit /b 1)
where node >nul 2>&1 || (echo ERROR: Node.js was not found on PATH.& exit /b 1)
node --version
set "NPM_CMD=npm"
where npm >nul 2>&1
if errorlevel 1 if exist ".tools\node-v24.22.1-win-x64\npm.cmd" set "NPM_CMD=%CD%\.tools\node-v24.22.1-win-x64\npm.cmd"
if "%NPM_CMD%"=="npm" (where npm >nul 2>&1 || (echo ERROR: npm is missing. Install Node.js with npm, then reopen this terminal.& exit /b 1))
call "%NPM_CMD%" --version
if not exist "backend\.venv\Scripts\python.exe" python -m venv backend\.venv
if errorlevel 1 (echo ERROR: Could not create backend virtual environment.& exit /b 1)
echo [SmartVision] Installing Python dependencies...
backend\.venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 (echo ERROR: pip upgrade failed.& exit /b 1)
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
if errorlevel 1 (echo ERROR: Backend dependency installation failed.& exit /b 1)
echo [SmartVision] Installing frontend dependencies...
call "%NPM_CMD%" --prefix frontend install
if errorlevel 1 (echo ERROR: Frontend dependency installation failed.& exit /b 1)
if not exist models mkdir models
if not exist datasets mkdir datasets
if not exist logs mkdir logs
if not exist "models\plate_detector.pt" echo NOTE: Add a separately trained, licensed plate detector at models\plate_detector.pt. See docs\MODELS.md.
echo [SmartVision] Dependency setup finished. Run run_tests.bat before start.bat.
exit /b 0
