#requires -Version 7.1
$ErrorActionPreference = 'Stop'
$root = Resolve-Path (Join-Path $PSScriptRoot '../..')
$sources = @(
    Get-ChildItem (Join-Path $root 'Assets/Scripts/Combat/*.cs') -File
    Get-ChildItem (Join-Path $root 'Assets/Scripts/Progression/*.cs') -File
    Get-ChildItem (Join-Path $root 'Assets/Scripts/World/*.cs') -File
    Get-Item (Join-Path $PSScriptRoot 'ProgressionM2Tests.cs')
)
Add-Type -Path $sources.FullName

$json = Get-Content -LiteralPath (Join-Path $root 'Assets/Data/CombatConfig.json') -Raw -Encoding UTF8
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
[ProgressionM2Tests]::Run($config)
Write-Output 'PASS ProgressionM2Tests'
