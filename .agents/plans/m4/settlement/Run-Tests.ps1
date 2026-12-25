#requires -Version 7.1
param([Parameter(Mandatory)][string]$Tree, [switch]$Rooms)
$ErrorActionPreference = 'Stop'
$dir = Get-Item -LiteralPath $Tree
if ($dir.Parent.FullName -ne $PSScriptRoot -or $dir.Name -notlike 'run-*' -or $dir.LinkType) {
    throw 'Expected settlement/run-* private tree'
}
$env:TEMP = $env:TMP = $env:TMPDIR = $dir.FullName
$m4 = Split-Path -Parent $PSScriptRoot
$sources = @(
    foreach ($module in 'Combat', 'Progression', 'World', 'Input') {
        Get-ChildItem -LiteralPath (Join-Path $Tree "Assets/Scripts/$module") -Filter '*.cs' -File
    }
    Get-ChildItem -LiteralPath (Join-Path $Tree 'Tools/Tests') -Filter '*.cs' -File
    Get-Item -LiteralPath (Join-Path $m4 'level-cap/LevelCapTests.cs')
    if ($Rooms) {
        Get-Item -LiteralPath (Join-Path $PSScriptRoot 'ChapterRoomAdapter.cs')
        Get-Item -LiteralPath (Join-Path $PSScriptRoot 'SettlementTests.cs')
    }
)
Add-Type -Path $sources.FullName
$json = Get-Content -LiteralPath (Join-Path $Tree 'Assets/Data/CombatConfig.json') -Raw -Encoding UTF8
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
[ProgressionM2Tests]::Run($config)
[WorldM3Tests]::Run($config)
[LevelCapTests]::Run($config, $Tree)
Write-Output 'PASS ProgressionM2Tests / WorldM3Tests / LevelCapTests'
if ($Rooms) {
    $ledger = Import-Csv -LiteralPath (Join-Path $m4 'chapter-encounters/chapter1-experience-ledger.csv') -Encoding UTF8 |
        Select-Object RewardId,Trigger,Kind,XP,Required,RepeatPolicy
    $routes = Import-Csv -LiteralPath (Join-Path $m4 'chapter-encounters/chapter1-route-rewards.csv') -Encoding UTF8
    $fixture = New-Item -ItemType Directory -Path (Join-Path $Tree 'synthetic')
    [SettlementTests]::Run($config, [M4.ClaimPrototype.RewardRow[]]$ledger,
        [M4.ClaimPrototype.RouteRow[]]$routes, $fixture.FullName)
}
