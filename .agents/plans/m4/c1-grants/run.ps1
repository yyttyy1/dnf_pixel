#requires -Version 7.1
param([Parameter(Mandatory)][string]$Tree)
$ErrorActionPreference = 'Stop'
$dir = Get-Item -LiteralPath $Tree
if ($dir.Parent.FullName -ne $PSScriptRoot -or $dir.Name -notlike 'run-*' -or $dir.LinkType) {
    throw 'Expected an isolated c1-grants/run-* tree'
}
$sources = @(
    foreach ($module in 'Combat','Progression','World','Input') {
        Get-ChildItem -LiteralPath (Join-Path $Tree "Assets/Scripts/$module") -Filter '*.cs' -File
    }
    Get-Item -LiteralPath (Join-Path $Tree 'SettlementTests.cs')
    Get-Item -LiteralPath (Join-Path $PSScriptRoot 'GrantTests.cs')
)
Add-Type -Path $sources.FullName
$json = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $Tree 'Assets/Data/CombatConfig.json')
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
$ledger = Import-Csv -Encoding UTF8 -LiteralPath (Join-Path $Tree 'Planning/ExperienceLedger.csv') |
    Where-Object RewardId -Like 'c1_*' | Select-Object RewardId,Trigger,Kind,XP,Required,RepeatPolicy
$routes = Import-Csv -Encoding UTF8 -LiteralPath (Join-Path $Tree 'Config/ChapterRouteStep.csv')
$fixture = New-Item -ItemType Directory -Path (Join-Path $Tree 'synthetic')
[SettlementTests]::Run($config, [M4.ClaimPrototype.RewardRow[]]$ledger, [M4.ClaimPrototype.RouteRow[]]$routes, $fixture.FullName)
[SettlementTests]::Extra()
