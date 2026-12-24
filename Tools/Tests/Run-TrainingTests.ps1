#requires -Version 7.1
$ErrorActionPreference = 'Stop'
$root = Resolve-Path (Join-Path $PSScriptRoot '../..')
$sources = @(
    Get-ChildItem (Join-Path $root 'Assets/Scripts/Combat/*.cs') -File
    Get-Item (Join-Path $root 'Assets/Scripts/World/WorldDefinition.cs')
    Get-Item (Join-Path $root 'Assets/Scripts/Training/TrainingRoom.cs')
    Get-Item (Join-Path $PSScriptRoot 'SkillTimelineTests.cs')
    Get-Item (Join-Path $PSScriptRoot 'TrainingRoomTests.cs')
)
Add-Type -Path $sources.FullName

$json = Get-Content -LiteralPath (Join-Path $root 'Assets/Data/CombatConfig.json') -Raw -Encoding UTF8
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
[SkillTimelineTests]::Run($config)
Write-Output 'PASS SkillTimelineTests'
[TrainingRoomTests]::Run($config)
Write-Output 'PASS TrainingRoomTests'
