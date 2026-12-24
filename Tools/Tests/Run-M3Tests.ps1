#requires -Version 7.1
$ErrorActionPreference = 'Stop'
$root = Resolve-Path (Join-Path $PSScriptRoot '../..')
$sources = @(
    Get-ChildItem (Join-Path $root 'Assets/Scripts/Combat/*.cs') -File
    Get-ChildItem (Join-Path $root 'Assets/Scripts/Progression/*.cs') -File
    Get-ChildItem (Join-Path $root 'Assets/Scripts/World/*.cs') -File
    Get-Item (Join-Path $root 'Assets/Scripts/Input/InputKey.cs')
    Get-Item (Join-Path $root 'Assets/Scripts/Input/InputActionCatalog.cs')
    Get-Item (Join-Path $root 'Assets/Scripts/Input/InputProfile.cs')
    Get-Item (Join-Path $root 'Assets/Scripts/Input/ActionInputBuffer.cs')
    Get-Item (Join-Path $PSScriptRoot 'WorldM3Tests.cs')
)
Add-Type -Path $sources.FullName

$json = Get-Content -LiteralPath (Join-Path $root 'Assets/Data/CombatConfig.json') -Raw -Encoding UTF8
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
[WorldM3Tests]::Run($config)
Write-Output 'PASS WorldM3Tests'
