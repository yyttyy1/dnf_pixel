#requires -Version 7.4
param([switch]$Candidate)
$ErrorActionPreference = 'Stop'
$replay = Split-Path $PSScriptRoot -Parent
$root = Resolve-Path (Join-Path $replay '../../../..')
$sources = @(
    foreach ($module in 'Combat','Progression','World') {
        Get-ChildItem -LiteralPath (Join-Path $root "Assets/Scripts/$module") -Filter '*.cs' -File |
            Where-Object { !$Candidate -or $_.Name -ne 'AdventureSession.cs' }
    }
    Get-Item -LiteralPath (Join-Path $PSScriptRoot 'RetryCases.cs')
    Get-ChildItem -LiteralPath $replay -Filter '*.cs' -File
    if ($Candidate) { Get-Item -LiteralPath (Join-Path $env:TEMP 'AdventureSession.cs') }
)
Add-Type -Path $sources.FullName
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$data = Get-Content -LiteralPath (Join-Path $root 'Assets/Data/CombatConfig.json') -Raw -Encoding utf8
$config = [System.Text.Json.JsonSerializer]::Deserialize($data, [DnfPixel.Combat.CombatConfig], $options)
$inputText = Get-Content -LiteralPath (Join-Path $replay 'trials.json') -Raw -Encoding utf8
$tape = [System.Text.Json.JsonSerializer]::Deserialize($inputText, [M4.Replay.Tape], $options)
[M4.Replay.RetryCases]::CheckPending($config, $tape, $Candidate.IsPresent)
$kept = [M4.Replay.RetryCases]::CheckCompleted($config, $tape)
$result = [M4.Replay.Replay]::Verify($config, $tape, $null, [M4.Replay.Trials]::new()) | ConvertFrom-Json
@{
    candidate = $Candidate.IsPresent
    completedRetained = $kept
    inactiveRetained = 2
    successStale = $result.pendingEventProbe.staleSessionEvents.Count
    traceSha256 = $result.traceSha256
} | ConvertTo-Json -Compress
