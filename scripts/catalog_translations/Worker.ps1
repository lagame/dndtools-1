param([Parameter(Mandatory)][string]$RunId, [switch]$Pilot)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$privateRoot = Join-Path $env:LOCALAPPDATA 'dndtools-catalog-translations'
$runFolder = Join-Path $privateRoot "runs\$RunId"
New-Item -ItemType Directory -Path $runFolder -Force | Out-Null
$resultCode = 1
try {
    $settings = Get-Content -LiteralPath (Join-Path $privateRoot 'config.json') -Raw | ConvertFrom-Json
    $Host.UI.RawUI.WindowTitle = 'D&D Tools — Traduções automáticas PT-BR'
    Write-Host 'D&D TOOLS — TRADUÇÕES AUTOMÁTICAS' -ForegroundColor Cyan
    Write-Host 'Você pode acompanhar esta janela. Ctrl+C interrompe a rodada.'
    Write-Host "Relatórios: $privateRoot"
    Push-Location -LiteralPath $settings.repo
    try {
        $workerArgs = @('-X', 'utf8', '-u', (Join-Path $PSScriptRoot 'runner.py'), 'run', '--run-id', $RunId)
        if ($Pilot) { $workerArgs += '--pilot' }
        & $settings.python @workerArgs
        $resultCode = $LASTEXITCODE
    } finally {
        Pop-Location
    }
} catch {
    Write-Host "Não foi possível concluir: $_" -ForegroundColor Red
} finally {
    @{ exit_code = $resultCode; finished_at = (Get-Date).ToString('o') } |
        ConvertTo-Json | Set-Content -LiteralPath (Join-Path $runFolder 'done.json') -Encoding utf8
}
Write-Host ''
Write-Host "Rodada encerrada (código $resultCode). O resultado ficou salvo no relatório." -ForegroundColor Cyan
Write-Host 'Pressione Enter para fechar. A janela fecha automaticamente em 20 horas; o relatório permanece salvo.'
$viewerDeadline = (Get-Date).AddHours(20)
try {
    while ((Get-Date) -lt $viewerDeadline) {
        if ([Console]::KeyAvailable) {
            if ([Console]::ReadKey($true).Key -eq 'Enter') { break }
        }
        Start-Sleep -Seconds 1
    }
} catch { }
exit $resultCode
