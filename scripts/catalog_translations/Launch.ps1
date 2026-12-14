param([switch]$Pilot)
$ErrorActionPreference = 'Stop'
$privateRoot = Join-Path $env:LOCALAPPDATA 'dndtools-catalog-translations'
$runId = (Get-Date -Format 'yyyyMMddTHHmmss-') + [guid]::NewGuid().ToString('N').Substring(0,12)
$runFolder = Join-Path $privateRoot "runs\$runId"
New-Item -ItemType Directory -Path $runFolder -Force | Out-Null
$worker = (Join-Path $PSScriptRoot 'Worker.ps1').Replace("'", "''")
$command = "& '$worker' -RunId '$runId'"
if ($Pilot) { $command += ' -Pilot' }
$encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($command))
$shell = (Get-Command pwsh.exe).Source
$launchedAt = Get-Date
# The operator explicitly requested a visible window.
$window = Start-Process -FilePath $shell -WindowStyle Normal -ArgumentList @('-NoProfile', '-EncodedCommand', $encoded) -PassThru
$deadline = (Get-Date).AddMinutes(135)
while ((Get-Date) -lt $deadline) {
    $done = Join-Path $runFolder 'done.json'
    if (Test-Path -LiteralPath $done) {
        try { $result = Get-Content -LiteralPath $done -Raw | ConvertFrom-Json } catch { Start-Sleep -Seconds 1; continue }
        exit [int]$result.exit_code
    }
    if ($window.HasExited) {
        # The Windows console host may hand the window to Windows Terminal.
        $stateFile = Join-Path $runFolder 'status.json'
        if (Test-Path -LiteralPath $stateFile) {
            $state = Get-Content -LiteralPath $stateFile -Raw | ConvertFrom-Json
            if (-not (Get-Process -Id $state.pid -ErrorAction SilentlyContinue)) { exit 1 }
        } elseif ((Get-Date) -gt $launchedAt.AddMinutes(1)) { exit 1 }
    }
    Start-Sleep -Seconds 2
    $window.Refresh()
}
exit 1
