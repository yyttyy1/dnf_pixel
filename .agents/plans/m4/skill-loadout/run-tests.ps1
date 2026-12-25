#requires -Version 7.1
param([Parameter(Mandatory)][string]$Tree, [switch]$Battle)
$ErrorActionPreference = 'Stop'
$sources = @(
    foreach ($module in 'Combat', 'Progression', 'World', 'Input') {
        Get-ChildItem -Path (Join-Path $Tree "Assets/Scripts/$module/*.cs") -File
    }
    Get-ChildItem -Path (Join-Path $Tree 'Tools/Tests/*.cs') -File
    Get-Item -LiteralPath (Join-Path $PSScriptRoot 'LoadoutTests.cs')
)
if ($Battle) { Add-Type -Path $sources.FullName -CompilerOptions '/define:LOADOUT_BATTLE' }
else { Add-Type -Path $sources.FullName }
$json = Get-Content -LiteralPath (Join-Path $Tree 'Assets/Data/CombatConfig.json') -Raw -Encoding UTF8
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
$plan = Get-Content -LiteralPath (Join-Path $Tree 'plan.json') -Raw -Encoding UTF8 | ConvertFrom-Json
[LoadoutTests]::Run($config, $Tree, [string[]]$plan.SkillId, [string[]]$plan.PreferredEmptySlot)
[ProgressionM2Tests]::Run($config)
[WorldM3Tests]::Run($config)
Write-Output 'PASS ProgressionM2Tests + WorldM3Tests'
