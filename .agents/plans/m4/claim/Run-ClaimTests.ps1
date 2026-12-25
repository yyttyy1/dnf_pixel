#requires -Version 7.1
param([string]$PatchedRoot)
$ErrorActionPreference = 'Stop'
$m4 = Split-Path -Parent $PSScriptRoot
$sourceRoot = if ($PatchedRoot) { Resolve-Path -LiteralPath $PatchedRoot } else { Resolve-Path (Join-Path $m4 '../../..') }
$sourceFiles = @(
    foreach ($moduleName in 'Combat','Progression','World') {
        Get-ChildItem -LiteralPath (Join-Path $sourceRoot "Assets/Scripts/$moduleName") -Filter '*.cs' -File
    }
    Get-Item -LiteralPath (Join-Path $PSScriptRoot 'ChapterClaims.cs')
    Get-Item -LiteralPath (Join-Path $PSScriptRoot 'ClaimTests.cs')
    if (!$PatchedRoot) { Get-Item -LiteralPath (Join-Path $PSScriptRoot 'M3TestAdapter.cs') }
)
Add-Type -Path $sourceFiles.FullName
$json = Get-Content -LiteralPath (Join-Path $sourceRoot 'Assets/Data/CombatConfig.json') -Raw -Encoding UTF8
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
if (!$PatchedRoot) {
    # 在测试进程中使用草案 Lv.1–10，保留 Lv.10 向下一级的 500 门槛。
    $levels = Import-Csv -LiteralPath (Join-Path $m4 'progression/CharacterProgression.draft.csv') -Encoding UTF8
    foreach ($row in $config.progression) {
        $draft = $levels[$row.level - 1]
        $row.expToNext = [int]$draft.ExpToNext
        $row.unlocks = @($draft.Unlocks -split '\|' | Where-Object { $_ })
    }
}
$ledger = Import-Csv -LiteralPath (Join-Path $m4 'chapter-encounters/chapter1-experience-ledger.csv') -Encoding UTF8 |
    Select-Object RewardId,Trigger,Kind,XP,Required,RepeatPolicy
$routes = Import-Csv -LiteralPath (Join-Path $m4 'chapter-encounters/chapter1-route-rewards.csv') -Encoding UTF8
$runPath = Join-Path $PSScriptRoot ('claim-test-' + [guid]::NewGuid().ToString('N'))
$run = New-Item -ItemType Directory -Path $runPath
try {
    [M4.ClaimPrototype.ClaimTests]::Run($config, [M4.ClaimPrototype.RewardRow[]]$ledger,
        [M4.ClaimPrototype.RouteRow[]]$routes, $run.FullName)
} finally {
    Get-ChildItem -LiteralPath $run.FullName -File | ForEach-Object { Remove-Item -LiteralPath $_.FullName }
    [System.IO.Directory]::Delete($run.FullName)
}
