#requires -Version 7.1
param([Parameter(Mandatory)][string]$Tree)
$ErrorActionPreference = 'Stop'
$dir = Get-Item -LiteralPath $Tree
if ($dir.LinkType -or $dir.Parent.FullName -ne $PSScriptRoot -or $dir.Name -notlike 'run-*') {
    throw 'Expected a private profile-join/run-* tree'
}
$sources = @(
    foreach ($module in 'Combat', 'Progression', 'World', 'Input') {
        Get-ChildItem -LiteralPath (Join-Path $Tree "Assets/Scripts/$module") -Filter '*.cs' -File
    }
    Get-ChildItem -LiteralPath $Tree -Filter 'Version*.cs' -File
    Get-Item -LiteralPath (Join-Path $PSScriptRoot '../battle-join/BattlePilot.cs')
    Get-Item -LiteralPath (Join-Path $PSScriptRoot 'JoinTests.cs')
)
Add-Type -Path $sources.FullName
$json = Get-Content -LiteralPath (Join-Path $Tree 'Assets/Data/CombatConfig.json') -Raw -Encoding UTF8
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
$ledger = Import-Csv -LiteralPath (Join-Path $Tree 'Planning/ExperienceLedger.csv') -Encoding UTF8 |
    Select-Object RewardId,Trigger,Kind,XP,Required,RepeatPolicy
$routes = Import-Csv -LiteralPath (Join-Path $Tree 'Planning/RouteC1.csv') -Encoding UTF8
$regions = Import-Csv -LiteralPath (Join-Path $Tree 'Planning/Region.csv') -Encoding UTF8 |
    Select-Object Chapter,AreaId,EntryId,EntryLevel,ExitLevel
$nodes = Import-Csv -LiteralPath (Join-Path $Tree 'Planning/Node.csv') -Encoding UTF8 |
    Select-Object NodeId,AreaId,EncounterKind,Next,Side,RewardIds,Name,VisibleReturn,RequiredLevel
[JoinTests]::Run($config, [M4.ClaimPrototype.RewardRow[]]$ledger, [M4.ClaimPrototype.RouteRow[]]$routes,
    [DnfPixel.World.RegionLink[]]$regions, [DnfPixel.World.NodeLink[]]$nodes, $Tree)
