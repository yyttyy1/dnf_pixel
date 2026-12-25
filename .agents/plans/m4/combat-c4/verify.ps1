#requires -Version 7.1
param([Parameter(Mandatory)][string]$Tree)
$ErrorActionPreference = 'Stop'
$sources = @(
    Get-ChildItem (Join-Path $Tree 'Combat/*.cs') -File
    Get-ChildItem (Join-Path $PSScriptRoot '*.cs') -File
    Get-Item (Join-Path $PSScriptRoot '../../../../Tools/Tests/CombatCoreTests.cs')
)
Add-Type -Path $sources.FullName
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$json = Get-Content -LiteralPath (Join-Path $Tree 'court.json') -Raw -Encoding UTF8
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
[CombatCoreTests]::Run($config)
Write-Output 'PASS CombatCoreTests'
[CourtTests]::Run($config)
