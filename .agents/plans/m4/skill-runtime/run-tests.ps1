#requires -Version 7.1
param([Parameter(Mandatory)][string]$Tree)
$ErrorActionPreference = 'Stop'
$sources = @(
    foreach ($module in 'Combat', 'Progression', 'World', 'Input') {
        Get-ChildItem -Path (Join-Path $Tree "Assets/Scripts/$module/*.cs") -File
    }
    Get-ChildItem -Path (Join-Path $Tree 'Tools/Tests/*.cs') -File
    Get-Item -LiteralPath (Join-Path $PSScriptRoot 'RuntimeTests.cs')
)
Add-Type -Path $sources.FullName
$json = Get-Content -LiteralPath (Join-Path $Tree 'Assets/Data/CombatConfig.json') -Raw -Encoding UTF8
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
[CombatCoreTests]::Run($config)
Write-Output 'PASS CombatCoreTests'
[ProgressionM2Tests]::Run($config)
Write-Output 'PASS ProgressionM2Tests'
[WorldM3Tests]::Run($config)
Write-Output 'PASS WorldM3Tests'
[RuntimeTests]::Run($config)
Write-Output 'PASS RuntimeTests'
