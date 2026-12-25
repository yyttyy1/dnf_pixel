#requires -Version 7.1
param([Parameter(Mandatory)][ValidateSet('stock','turns','fixed','joined')] [string]$Mode)
$ErrorActionPreference = 'Stop'
$files = @(
    Get-ChildItem 'Assets/Scripts/Combat/*.cs','Assets/Scripts/World/*.cs','Assets/Scripts/Progression/*.cs' -File
    Get-Item 'WallStep.cs','EnemyTurnsTests.cs','BellTurnsTests.cs'
)
Add-Type -Path $files.FullName
$json = Get-Content -LiteralPath 'Assets/Data/CombatConfig.json' -Raw -Encoding utf8
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$cfg = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
$turns = $Mode -in 'turns','joined'
$fixed = $Mode -in 'fixed','joined'
[WallStep]::Run($cfg, $Mode, $turns, $fixed)
# The upstream 'before' assertion specifically expects a missed wall at 310 px.
# WallStep.Natural checks those exact same commands for all four combinations.
if ($Mode -ne 'fixed') {
    [IO.File]::WriteAllText("$Mode-enemy.csv", [EnemyTurnsTests]::Replay($cfg, !$turns))
}
[IO.File]::WriteAllText("$Mode-bell.csv", [BellTurnsTests]::Replay($cfg, !$turns))
