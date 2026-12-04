@echo off
setlocal
cd /d "%~dp0"
if not exist "logs\temp" mkdir "logs\temp"
set "TEMP=%CD%\logs\temp"
set "TMP=%CD%\logs\temp"
if not exist "backend\.venv\Scripts\python.exe" (echo Run setup.bat first.& exit /b 1)
echo [SmartVision] Backend unit tests...
backend\.venv\Scripts\python.exe -m pytest backend\tests -q
if errorlevel 1 (echo Backend tests failed.& exit /b 1)
set "NPM_CMD=npm"
where npm >nul 2>&1
if errorlevel 1 if exist ".tools\node-v24.22.1-win-x64\npm.cmd" set "NPM_CMD=%CD%\.tools\node-v24.22.1-win-x64\npm.cmd"
if "%NPM_CMD%"=="npm" (where npm >nul 2>&1 || (echo NOTE: npm unavailable; frontend tests/build were not run.& exit /b 2))
if not exist "frontend\node_modules" (echo NOTE: frontend dependencies missing; frontend tests/build were not run.& exit /b 2)
echo [SmartVision] Frontend tests...
call "%NPM_CMD%" --prefix frontend test
if errorlevel 1 (echo Frontend tests failed.& exit /b 1)
echo [SmartVision] Production bundle...
call "%NPM_CMD%" --prefix frontend run build
if errorlevel 1 (echo Frontend build failed.& exit /b 1)
echo All configured checks passed.
