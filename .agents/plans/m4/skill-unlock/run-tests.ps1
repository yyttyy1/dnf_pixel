#requires -Version 7.1
param([Parameter(Mandatory)][string]$Tree)
$ErrorActionPreference = 'Stop'
$sources = @(
    foreach ($module in 'Combat', 'Progression', 'World', 'Input') {
        Get-ChildItem -Path (Join-Path $Tree "Assets/Scripts/$module/*.cs") -File
    }
    Get-ChildItem -Path (Join-Path $Tree 'Tools/Tests/*.cs') -File
    Get-Item -LiteralPath (Join-Path $PSScriptRoot '../claim/ChapterClaims.cs')
    Get-Item -LiteralPath (Join-Path $PSScriptRoot '../integration/LegacyBridge.cs')
    Get-Item -LiteralPath (Join-Path $PSScriptRoot 'SkillUnlockTests.cs')
)
Add-Type -Path $sources.FullName
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$options.NumberHandling = [System.Text.Json.Serialization.JsonNumberHandling]::AllowReadingFromString
$json = Get-Content -LiteralPath (Join-Path $Tree 'Assets/Data/CombatConfig.json') -Raw -Encoding UTF8
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
$ledgerJson = Get-Content -LiteralPath (Join-Path $Tree 'ledger.json') -Raw -Encoding UTF8
$ledger = [System.Text.Json.JsonSerializer]::Deserialize($ledgerJson, [M4.ClaimPrototype.RewardRow[]], $options)
[CombatCoreTests]::Run($config)
[ProgressionM2Tests]::Run($config)
[WorldM3Tests]::Run($config)
Write-Output 'PASS CombatCoreTests, ProgressionM2Tests, WorldM3Tests'
[SkillUnlockTests]::Run($config, $ledger, $Tree)
