#requires -Version 7.1
param([Parameter(Mandatory)][string]$Tree)
$ErrorActionPreference = 'Stop'
$sources = @(
    Get-ChildItem -LiteralPath (Join-Path $Tree 'Assets/Scripts/Combat') -Filter '*.cs' -File
    Get-Item -LiteralPath (Join-Path $Tree 'Assets/Scripts/World/WorldDefinition.cs')
    Get-Item -LiteralPath (Join-Path $PSScriptRoot 'MineEncounter.cs')
    Get-Item -LiteralPath (Join-Path $PSScriptRoot 'MineTests.cs')
)
Add-Type -Path $sources.FullName
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$json = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $Tree 'Assets/Data/CombatConfig.json')
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
[MineTests]::Run($config, $PSScriptRoot)
