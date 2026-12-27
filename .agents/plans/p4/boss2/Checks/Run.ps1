#requires -Version 7.1
param([string]$Assets=(Join-Path $PSScriptRoot '../../../../tmp/m4-sound-win64/Project/Assets'))
$ErrorActionPreference = 'Stop'
$m4 = Join-Path $PSScriptRoot '../../../m4'
$cs = @(
    Get-ChildItem -LiteralPath (Join-Path $Assets 'Scripts/Combat') -Filter '*.cs' -File | Where-Object Name -ne 'MineEncounter.cs'
    Get-Item -LiteralPath (Join-Path $Assets 'Scripts/World/WorldDefinition.cs')
    Get-Item -LiteralPath (Join-Path $PSScriptRoot '../Replace/Combat/MineEncounter.cs')
    Get-Item -LiteralPath (Join-Path $m4 'battle-join/BattlePilot.cs')
    Get-Item -LiteralPath (Join-Path $PSScriptRoot 'ForemanTests.cs')
)
Add-Type -Path $cs.FullName
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$json = Get-Content -LiteralPath (Join-Path $Assets 'Data/CombatConfig.json') -Raw -Encoding UTF8
$cfg = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
[ForemanTests]::Run($cfg)
$records = (Get-Content -LiteralPath (Join-Path $m4 'mine-balance/report.json') -Raw -Encoding UTF8 | ConvertFrom-Json).roster
foreach ($row in $records | Where-Object key -Like 'C2-04/*') {
    [ForemanTests]::RunPreset($row.key,$row.MaxHp,$row.AttackScale,$row.DamageReductionPercent,$row.DamageTakenPercent)
}
