#requires -Version 7.1
param([Parameter(Mandatory)][string]$Tree)
$ErrorActionPreference = 'Stop'
$dir = Get-Item -LiteralPath $Tree
if ($dir.LinkType -or $dir.Parent.FullName -ne $PSScriptRoot -or $dir.Name -notlike 'run-*') {
    throw 'Only a private save-v3/run-* tree may be used.'
}
$env:TEMP = $env:TMP = $env:TMPDIR = $dir.FullName
$sources = @(
    foreach ($module in 'Combat', 'Progression', 'World', 'Input') {
        Get-ChildItem -LiteralPath (Join-Path $Tree "Assets/Scripts/$module") -Filter '*.cs' -File
    }
    Get-ChildItem -LiteralPath $Tree -Filter 'Version*.cs' -File
    Get-ChildItem -LiteralPath (Join-Path $Tree 'Tools/Tests') -Filter '*M?Tests.cs' -File
    Get-Item -LiteralPath (Join-Path $PSScriptRoot 'SaveV3Tests.cs')
)
Add-Type -Path $sources.FullName
$json = Get-Content -LiteralPath (Join-Path $Tree 'Assets/Data/CombatConfig.json') -Raw -Encoding UTF8
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
$ledger = Import-Csv -LiteralPath (Join-Path $PSScriptRoot '../chapter-encounters/chapter1-experience-ledger.csv') -Encoding UTF8 |
    Select-Object RewardId,Trigger,Kind,XP,Required,RepeatPolicy
$test = New-Item -ItemType Directory -Path (Join-Path $Tree ('saves-' + [guid]::NewGuid().ToString('N')))
[SaveV3Tests]::Run($config, [M4.ClaimPrototype.RewardRow[]]$ledger, $test.FullName)
[ProgressionM2Tests]::Run($config)
Write-Output 'PASS M2 regression'
[WorldM3Tests]::Run($config)
Write-Output 'PASS M3 regression'
