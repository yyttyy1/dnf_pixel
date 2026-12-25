#requires -Version 7.1
param([Parameter(Mandatory)] [string] $Tree)
$ErrorActionPreference = 'Stop'
$sources = @(
    foreach ($module in 'Combat', 'Progression', 'World', 'Input') {
        Get-ChildItem (Join-Path $Tree "Assets/Scripts/$module/*.cs") -File
    }
    Get-Item (Join-Path $PSScriptRoot 'RiftBattle.cs')
    Get-Item (Join-Path $PSScriptRoot 'RiftChecks.cs')
)
Add-Type -Path $sources.FullName
$json = Get-Content -LiteralPath (Join-Path $Tree 'Assets/Data/CombatConfig.json') -Raw -Encoding utf8
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
$entries = Get-Content (Join-Path $Tree 'entry.json') -Raw | ConvertFrom-Json
[RiftChecks]::Run($config, [int[]]$entries)
