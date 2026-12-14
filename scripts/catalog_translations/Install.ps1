param(
    [Parameter(Mandatory)][string]$LegacyTransport,
    [string]$RepoRoot = 'C:\Users\Cris\source\repos\dndtools'
)
$ErrorActionPreference = 'Stop'
if ((Get-TimeZone).Id -ne 'E. South America Standard Time') {
    throw 'Confira o fuso do Windows antes de registrar meia-noite de Brasília. Nenhum fuso foi alterado.'
}
$taskName = 'DndTools-Traducao-Diaria-PTBR'
$existing = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
if ($existing -and $existing.State -eq 'Running') { throw 'A rotina está executando. Aguarde antes de reinstalar.' }
$privateRoot = Join-Path $env:LOCALAPPDATA 'dndtools-catalog-translations'
$installRoot = Join-Path $privateRoot 'code'
New-Item -ItemType Directory -Path $installRoot -Force | Out-Null
$sid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
& icacls.exe $privateRoot /inheritance:r /grant:r "*${sid}:(OI)(CI)F" '*S-1-5-18:(OI)(CI)F' | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Não foi possível proteger o diretório privado.' }
Get-ChildItem -LiteralPath $PSScriptRoot -File | Where-Object { $_.Extension -in '.py','.ps1' } | ForEach-Object {
    Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $installRoot $_.Name) -Force
}
& py -3 -X utf8 (Join-Path $installRoot 'runner.py') init --legacy-transport $LegacyTransport --repo $RepoRoot
if ($LASTEXITCODE -ne 0) { throw 'Inicialização falhou; tarefa não registrada.' }
$shell = (Get-Command pwsh.exe).Source
$launch = Join-Path $installRoot 'Launch.ps1'
$action = New-ScheduledTaskAction -Execute $shell -Argument "-NoProfile -WindowStyle Hidden -File `"$launch`"" -WorkingDirectory $RepoRoot
$trigger = New-ScheduledTaskTrigger -Daily -At '00:00'
$identity = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$principal = New-ScheduledTaskPrincipal -UserId $identity -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 135) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Description 'Tradução editorial diária D&D Tools, 00h Brasília, até 2 horas, com janela visível e backup por lote.' -Force | Out-Null
$saved = Get-ScheduledTask -TaskName $taskName
if (-not $saved.Settings.StartWhenAvailable -or $saved.Principal.LogonType -ne 'Interactive') { throw 'A tarefa salva não corresponde à configuração esperada.' }
Write-Host "Tarefa registrada: $taskName — diariamente às 00h (Brasília), sem data final."
Write-Host "Execução visível; computador ligado e sessão conectada. Relatório: $privateRoot\RELATORIO.md"
