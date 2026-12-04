$ErrorActionPreference = 'Continue'
$Root = Split-Path -Parent $PSScriptRoot
$LogDir = Join-Path $Root 'logs'
foreach ($Name in @('backend','frontend')) {
    $PidPath = Join-Path $LogDir "$Name.pid"
    if (Test-Path -LiteralPath $PidPath) {
        $ProcessId = [int](Get-Content -LiteralPath $PidPath -Raw)
        $Process = Get-Process -Id $ProcessId -ErrorAction SilentlyContinue
        $CommandLine = (Get-CimInstance Win32_Process -Filter "ProcessId = $ProcessId" -ErrorAction SilentlyContinue).CommandLine
        $IsExpected = $CommandLine -and $CommandLine.Contains($Root) -and (($Name -eq 'backend' -and $CommandLine.Contains('uvicorn app.main:app')) -or ($Name -eq 'frontend' -and $CommandLine.Contains('npm run dev')))
        if ($Process -and $IsExpected) { & taskkill.exe /PID $ProcessId /T /F | Out-Null; Write-Host "Stopped $Name process tree (PID $ProcessId)." }
        elseif ($Process) { Write-Warning "PID $ProcessId no longer matches the $Name service; leaving it untouched." }
        Remove-Item -LiteralPath $PidPath -Force
    }
}
