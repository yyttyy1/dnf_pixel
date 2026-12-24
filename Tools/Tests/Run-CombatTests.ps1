#requires -Version 7.1
$ErrorActionPreference = 'Stop'
$root = Resolve-Path (Join-Path $PSScriptRoot '../..')
$sources = @(
    Get-ChildItem (Join-Path $root 'Assets/Scripts/Combat/*.cs') -File
    Get-Item (Join-Path $root 'Assets/Scripts/World/WorldDefinition.cs')
    Get-Item (Join-Path $root 'Assets/Scripts/Input/InputKey.cs')
    Get-Item (Join-Path $root 'Assets/Scripts/Input/InputActionCatalog.cs')
    Get-Item (Join-Path $root 'Assets/Scripts/Input/InputProfile.cs')
    Get-Item (Join-Path $root 'Assets/Scripts/Input/ActionInputBuffer.cs')
    Get-Item (Join-Path $root 'Assets/Scripts/Input/KeyBindingCapturePolicy.cs')
    Get-Item (Join-Path $root 'Assets/Scripts/Input/InputSettingsCodec.cs')
    Get-Item (Join-Path $root 'Assets/Scripts/Input/InputSettingsStore.cs')
    Get-Item (Join-Path $PSScriptRoot 'InputMappingTests.cs')
    Get-Item (Join-Path $PSScriptRoot 'CombatCoreTests.cs')
)
Add-Type -Path $sources.FullName

$json = Get-Content -LiteralPath (Join-Path $root 'Assets/Data/CombatConfig.json') -Raw -Encoding UTF8
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
[CombatCoreTests]::Run($config)
Write-Output 'PASS CombatCoreTests'
[InputMappingTests]::Run($config)
Write-Output 'PASS InputMappingTests'
