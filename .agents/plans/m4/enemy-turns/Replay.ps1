#requires -Version 7.1
param([Parameter(Mandatory)][ValidateSet('before','after')] [string]$Mode,
      [Parameter(Mandatory)] [string]$Project)
$ErrorActionPreference = 'Stop'
$sources = @(
    Get-ChildItem "$Project/Assets/Scripts/Combat/*.cs" -File
    Get-ChildItem "$Project/Assets/Scripts/Progression/*.cs" -File
    Get-ChildItem "$Project/Assets/Scripts/World/*.cs" -File
    Get-Item "$PSScriptRoot/EnemyTurnsTests.cs"
    Get-Item "$PSScriptRoot/BellTurnsTests.cs"
)
Add-Type -Path $sources.FullName
$json = Get-Content -LiteralPath "$Project/Assets/Data/CombatConfig.json" -Raw -Encoding utf8
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$cfg = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
$log = [EnemyTurnsTests]::Replay($cfg, $Mode -eq 'before')
[IO.File]::WriteAllText("$PSScriptRoot/$Mode.csv", $log)
Write-Output "PASS $Mode EnemyTurnsTests"
$bellLog = [BellTurnsTests]::Replay($cfg, $Mode -eq 'before')
[IO.File]::WriteAllText("$PSScriptRoot/$Mode-bell.csv", $bellLog)
Write-Output "PASS $Mode BellTurnsTests"
