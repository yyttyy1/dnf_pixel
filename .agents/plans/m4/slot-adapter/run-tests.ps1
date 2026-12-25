#requires -Version 7.1
param([Parameter(Mandatory)][string]$Tree, [switch]$WriteLegacy)
$ErrorActionPreference = 'Stop'
$sources = @(
    foreach ($module in 'Combat', 'Progression', 'World', 'Input') {
        Get-ChildItem -Path (Join-Path $Tree "Assets/Scripts/$module/*.cs") -File
    }
    if ($WriteLegacy) {
        Get-Item -LiteralPath (Join-Path $PSScriptRoot 'LegacyFixtures.cs')
    } else {
        Get-ChildItem -Path (Join-Path $Tree 'Tools/Tests/*.cs') -File
        Get-Item -LiteralPath (Join-Path $PSScriptRoot 'SlotTests.cs')
    }
)
Add-Type -Path $sources.FullName
if ($WriteLegacy) {
    [LegacyFixtures]::Write($Tree)
    Write-Output 'PASS old four-slot writer v0, v1, v2 and v2-max'
    exit 0
}
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$json = Get-Content -LiteralPath (Join-Path $Tree 'Assets/Data/CombatConfig.json') -Raw -Encoding UTF8
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
$templates = Get-Content -LiteralPath (Join-Path $Tree 'templates.json') -Raw -Encoding UTF8
$rows = [System.Text.Json.JsonSerializer]::Deserialize($templates, [System.Collections.Generic.Dictionary[string,string][]], $options)
[ProgressionM2Tests]::Run($config)
Write-Output 'PASS ProgressionM2Tests'
[WorldM3Tests]::Run($config)
Write-Output 'PASS WorldM3Tests'
[SlotTests]::Run($config, $Tree, $rows)
Write-Output 'PASS SlotTests'
