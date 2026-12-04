$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$BackendDir = Join-Path $Root 'backend'
$FrontendDir = Join-Path $Root 'frontend'
$LogDir = Join-Path $Root 'logs'
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$LocalNode = Join-Path $Root '.tools\node-v24.22.1-win-x64'
if (Test-Path -LiteralPath (Join-Path $LocalNode 'npm.cmd')) { $env:PATH = "$LocalNode;$env:PATH" }
$BackendCommand = "cd /d `"$BackendDir`" && `"$BackendDir\.venv\Scripts\python.exe`" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 > `"$LogDir\backend.log`" 2>&1"
$FrontendCommand = "cd /d `"$FrontendDir`" && npm run dev > `"$LogDir\frontend.log`" 2>&1"
$Backend = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', $BackendCommand) -WorkingDirectory $BackendDir -WindowStyle Hidden -PassThru
$Frontend = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', $FrontendCommand) -WorkingDirectory $FrontendDir -WindowStyle Hidden -PassThru
$Backend.Id | Set-Content -LiteralPath (Join-Path $LogDir 'backend.pid')
$Frontend.Id | Set-Content -LiteralPath (Join-Path $LogDir 'frontend.pid')
Write-Host "Backend PID $($Backend.Id): http://127.0.0.1:8000/docs"
Write-Host "Frontend PID $($Frontend.Id): http://127.0.0.1:5173"
Write-Host "Startup logs: $LogDir\backend.log and $LogDir\frontend.log"
