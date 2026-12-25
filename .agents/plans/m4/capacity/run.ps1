#requires -Version 7.1
param([Parameter(Mandatory)][string]$Tree)
$ErrorActionPreference = 'Stop'
$base = (Resolve-Path -LiteralPath $PSScriptRoot).Path + [IO.Path]::DirectorySeparatorChar
$Tree = (Resolve-Path -LiteralPath $Tree).Path
if (!$Tree.StartsWith($base, [StringComparison]::OrdinalIgnoreCase)) { throw 'Expected private fixture path' }
$sources = @(Get-ChildItem -LiteralPath $Tree -Filter '*.cs' -Recurse -File)
Add-Type -Path $sources.FullName
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$json = Get-Content -LiteralPath (Join-Path $Tree 'CombatConfig.json') -Encoding UTF8 -Raw
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
if ([DnfPixel.Progression.ProgressionService]::InventoryCapacity -eq 24) {
    [ProgressionM2Tests]::Run($config)
    [WorldM3Tests]::Run($config)
    Write-Output 'PASS M2 + M3 regressions on 24'
}
[CapacityTests]::Run($config, $Tree)
