#requires -Version 7.1
param([Parameter(Mandatory)][string]$Tree)
$ErrorActionPreference = 'Stop'
$dir = Get-Item -LiteralPath $Tree
if ($dir.Parent.FullName -ne $PSScriptRoot -or $dir.Name -notlike 'run-*' -or $dir.LinkType) {
    throw 'Expected workshop/run-* private tree'
}
$sources = @(
    foreach ($module in 'Combat', 'Progression', 'World', 'Input') {
        Get-ChildItem -LiteralPath (Join-Path $Tree "Assets/Scripts/$module") -Filter '*.cs' -File
    }
    Get-ChildItem -LiteralPath $Tree -Filter 'Version*.cs' -File
    Get-ChildItem -LiteralPath (Join-Path $Tree 'Tools/Tests') -Filter '*.cs' -File
    Get-Item -LiteralPath (Join-Path $PSScriptRoot 'WorkshopTests.cs')
)
Add-Type -Path $sources.FullName
$json = Get-Content -LiteralPath (Join-Path $Tree 'CombatConfig.json') -Raw -Encoding UTF8
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
[ProgressionM2Tests]::Run($config)
[WorldM3Tests]::Run($config)
Write-Output 'PASS ProgressionM2Tests + WorldM3Tests'
$m4 = Split-Path -Parent $PSScriptRoot
$ledger = Import-Csv -LiteralPath (Join-Path $m4 'chapter-encounters/chapter1-experience-ledger.csv') -Encoding UTF8 |
    Select-Object RewardId,Trigger,Kind,XP,Required,RepeatPolicy
$templates = Import-Csv -LiteralPath (Join-Path $m4 'equipment/Preset.csv') -Encoding UTF8 | ConvertTo-Json -AsArray
$sets = [System.Text.Json.JsonSerializer]::Deserialize($templates, [System.Collections.Generic.Dictionary[string,string][]], $options)
[WorkshopTests]::Run($config, $Tree, [M4.ClaimPrototype.RewardRow[]]$ledger, $sets)
