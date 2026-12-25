#requires -Version 7.1
param([Parameter(Mandatory)][string]$Tree, [ValidateSet('Quick','Full','Workshop')] [string]$Mode)
$ErrorActionPreference = 'Stop'
$dir = Get-Item -LiteralPath $Tree
if ($dir.Parent.FullName -ne $PSScriptRoot -or $dir.Name -notlike 'run-*' -or $dir.LinkType) {
    throw 'Expected a regional-claims/run-* tree'
}
$m4 = Split-Path $PSScriptRoot -Parent
$sources = @(
    foreach ($module in 'Combat', 'Input', 'Progression', 'World') {
        Get-ChildItem -LiteralPath (Join-Path $Tree "Assets/Scripts/$module") -File -Filter '*.cs'
    }
    if ($Mode -eq 'Workshop') {
        Get-Item -LiteralPath (Join-Path $PSScriptRoot 'WorkshopBridgeTests.cs')
    } else {
        Get-Item -LiteralPath (Join-Path $m4 'settlement/ChapterRoomAdapter.cs')
        Get-Item -LiteralPath (Join-Path $m4 'settlement/SettlementTests.cs')
        Get-Item -LiteralPath (Join-Path $PSScriptRoot 'RegionalTests.cs')
    }
)
Add-Type -Path $sources.FullName
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
function Read-Combat([string] $directory) {
    $raw = Get-Content -Raw -Encoding utf8 -LiteralPath (Join-Path $directory 'Assets/Data/CombatConfig.json')
    [System.Text.Json.JsonSerializer]::Deserialize($raw, [DnfPixel.Combat.CombatConfig], $options)
}
$base = Read-Combat $Tree
$data = Read-Combat (Join-Path $m4 'data-bridge/candidate')
$ledger = Import-Csv -LiteralPath @(
    (Join-Path $m4 'chapter-encounters/chapter1-experience-ledger.csv')
    (Join-Path $m4 'regions/experience-ledger.csv')
) -Encoding utf8 | Select-Object RewardId,Trigger,Kind,XP,Required,RepeatPolicy
$routes = Import-Csv -LiteralPath (Join-Path $m4 'chapter-encounters/chapter1-route-rewards.csv') -Encoding utf8
$c1 = $ledger | Where-Object { $_.RewardId -like 'c1_*' }
$regions = Import-Csv -LiteralPath (Join-Path $m4 'regions/regions.csv') -Encoding utf8 |
    Select-Object Chapter,AreaId,EntryId,EntryLevel,ExitLevel
$nodes = Import-Csv -LiteralPath (Join-Path $m4 'regions/nodes.csv') -Encoding utf8 |
    Select-Object NodeId,AreaId,EncounterKind,Next,Side,RewardIds,Name,VisibleReturn,RequiredLevel
if ($Mode -eq 'Workshop') {
    [WorkshopBridgeTests]::Run($base, $data, [DnfPixel.World.RegionLink[]]$regions, [DnfPixel.World.NodeLink[]]$nodes,
        [M4.ClaimPrototype.RewardRow[]]$ledger, $Tree)
} else {
    [SettlementTests]::Run($base, [M4.ClaimPrototype.RewardRow[]]$c1, [M4.ClaimPrototype.RouteRow[]]$routes, $Tree)
    [RegionalTests]::Run($base, $data, [DnfPixel.World.RegionLink[]]$regions, [DnfPixel.World.NodeLink[]]$nodes,
        [M4.ClaimPrototype.RewardRow[]]$ledger, $Tree, ($Mode -eq 'Quick'))
}
