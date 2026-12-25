#requires -Version 7.1
param([Parameter(Mandatory)][string]$Tree)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath $Tree).Path
if ((Split-Path $root -Parent) -ne $PSScriptRoot -or (Split-Path $root -Leaf) -notlike 'run-*') {
    throw 'Use verify.py to prepare an isolated tree.'
}
$m4 = Split-Path $PSScriptRoot -Parent
$src = @(
    Get-ChildItem -LiteralPath (Join-Path $root 'Assets/Scripts') -File -Recurse -Filter '*.cs'
    Get-ChildItem -LiteralPath $PSScriptRoot -File -Filter '*.cs'
)
Add-Type -Path $src.FullName
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$json = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $root 'Assets/Data/CombatConfig.json')
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
$regions = Import-Csv -Encoding utf8 -LiteralPath (Join-Path $m4 'regions/regions.csv') |
    Select-Object Chapter, AreaId, EntryId, EntryLevel, ExitLevel
$nodes = Import-Csv -Encoding utf8 -LiteralPath (Join-Path $m4 'regions/nodes.csv') |
    Select-Object NodeId, AreaId, EncounterKind, Next, Side, RewardIds, Name, VisibleReturn, RequiredLevel
$ledger = Import-Csv -Encoding utf8 -LiteralPath @(
    (Join-Path $m4 'chapter-encounters/chapter1-experience-ledger.csv')
    (Join-Path $m4 'regions/experience-ledger.csv')
) | Select-Object RewardId, Trigger
[ChapterRouteTests]::Run($config, [DnfPixel.World.RegionLink[]]$regions,
    [DnfPixel.World.NodeLink[]]$nodes, [DnfPixel.World.RewardLink[]]$ledger, $root)
