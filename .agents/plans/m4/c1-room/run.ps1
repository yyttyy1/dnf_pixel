#requires -Version 7.1
param([Parameter(Mandatory)] [string]$Tree)
$ErrorActionPreference = 'Stop'
$copy = Get-Item -LiteralPath $Tree
if ($copy.Parent.FullName -ne $PSScriptRoot -or $copy.LinkType -or $copy.Name -notlike 'run-*') {
    throw 'Expected a private c1-room/run-* tree'
}
$env:TEMP = $env:TMP = $env:TMPDIR = $copy.FullName
$m4 = Split-Path -Parent $PSScriptRoot
$sources = @(
    foreach ($module in 'Combat','Progression','World','Input') {
        Get-ChildItem -LiteralPath (Join-Path $Tree "Assets/Scripts/$module") -Filter '*.cs' -File
    }
    Get-ChildItem -LiteralPath (Join-Path $Tree 'Tools/Tests') -Filter '*.cs' -File
    Get-Item -LiteralPath (Join-Path $m4 'claim/ChapterClaims.cs')
    Get-Item -LiteralPath (Join-Path $m4 'claim/M3TestAdapter.cs')
    Get-Item -LiteralPath (Join-Path $PSScriptRoot 'ChapterRoomTests.cs')
)
Add-Type -Path $sources.FullName
$json = Get-Content -LiteralPath (Join-Path $Tree 'Assets/Data/CombatConfig.json') -Raw -Encoding UTF8
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
[CombatCoreTests]::Run($config)
[WorldM3Tests]::Run($config)
Write-Output 'PASS existing CombatCoreTests + WorldM3Tests'
$ledger = Import-Csv -LiteralPath (Join-Path $m4 'chapter-encounters/chapter1-experience-ledger.csv') -Encoding UTF8 |
    Select-Object RewardId,Trigger,Kind,XP,Required,RepeatPolicy
$routes = Import-Csv -LiteralPath (Join-Path $Tree 'Config/ChapterRouteStep.csv') -Encoding UTF8
[ChapterRoomTests]::Run($config, [M4.ClaimPrototype.RewardRow[]]$ledger, [M4.ClaimPrototype.RouteRow[]]$routes, $Tree)
