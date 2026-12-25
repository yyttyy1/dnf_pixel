#requires -Version 7.1
param([string]$PatchedRoot, [switch]$OnlyExtra)
$ErrorActionPreference = 'Stop'
$m4 = Split-Path -Parent $PSScriptRoot
$level = Join-Path $m4 'level-cap'
$claim = Join-Path $m4 'claim'
# Keep the originals intact. Each script uses $PSScriptRoot (or __file__) for its scratch area.
foreach ($name in 'verify.py','level-cap.patch','run-tests.ps1','LevelCapTests.cs','deferred-unlocks.csv') {
    Copy-Item -LiteralPath (Join-Path $level $name) -Destination $PSScriptRoot -Force
}
foreach ($name in 'Run-ClaimTests.ps1','ChapterClaims.cs','ClaimTests.cs') {
    Copy-Item -LiteralPath (Join-Path $claim $name) -Destination $PSScriptRoot -Force
}
if (!$PatchedRoot) {
    $run = & python -B (Join-Path $PSScriptRoot 'verify.py') --keep
    $run | Write-Output
    if ($LASTEXITCODE) { throw "verify.py exited $LASTEXITCODE" }
    $PatchedRoot = ($run | Where-Object { $_ -like 'Isolated tree: *' }) -replace '^Isolated tree: ', ''
}
$tree = Get-Item -LiteralPath $PatchedRoot
if ($tree.Parent.FullName -ne $PSScriptRoot -or $tree.Name -notlike 'run-*' -or $tree.LinkType) {
    throw 'Expected a private integration/run-* directory.'
}
$env:TEMP = $env:TMP = $env:TMPDIR = $tree.FullName
if (!$OnlyExtra) {
    & pwsh -NoProfile -File (Join-Path $PSScriptRoot 'Run-ClaimTests.ps1') -PatchedRoot $tree.FullName
    if ($LASTEXITCODE) { throw "Run-ClaimTests.ps1 exited $LASTEXITCODE" }
}
$sources = @(
    foreach ($module in 'Combat', 'Progression', 'World') {
        Get-ChildItem -LiteralPath (Join-Path $tree.FullName "Assets/Scripts/$module") -Filter '*.cs' -File
    }
    Get-Item -LiteralPath (Join-Path $PSScriptRoot 'ChapterClaims.cs')
    Get-Item -LiteralPath (Join-Path $PSScriptRoot 'IntegrationTests.cs')
    Get-Item -LiteralPath (Join-Path $PSScriptRoot 'LegacyBridge.cs')
)
Add-Type -Path $sources.FullName
$json = Get-Content -LiteralPath (Join-Path $tree.FullName 'Assets/Data/CombatConfig.json') -Raw -Encoding UTF8
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
$ledger = Import-Csv -LiteralPath (Join-Path $m4 'chapter-encounters/chapter1-experience-ledger.csv') -Encoding UTF8 |
    Select-Object RewardId,Trigger,Kind,XP,Required,RepeatPolicy
$routes = Import-Csv -LiteralPath (Join-Path $m4 'chapter-encounters/chapter1-route-rewards.csv') -Encoding UTF8
$test = New-Item -ItemType Directory -Path (Join-Path $tree.FullName ('extra-' + [guid]::NewGuid().ToString('N')))
[M4.Integration.IntegrationTests]::Run($config, [M4.ClaimPrototype.RewardRow[]]$ledger,
    [M4.ClaimPrototype.RouteRow[]]$routes, $test.FullName)
