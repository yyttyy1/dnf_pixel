#requires -Version 7.4
param([Parameter(Mandatory)][string]$Tree)
$ErrorActionPreference = "Stop"
$run = Get-Item -LiteralPath $Tree
$box = $run.Parent.Parent.Parent.Parent.Parent
if ($box.Parent.FullName -ne (Split-Path $PSScriptRoot -Parent) -or $box.Name -notlike "run-*" -or
    $run.FullName -ne (Join-Path $box.FullName ".agents/plans/m4/f2/run-case") -or $run.LinkType) { throw "Expected F2 private tree" }
$sources = @(
    foreach ($module in "Combat", "Progression", "World", "Input", "SoloTrial") {
        Get-ChildItem -LiteralPath "$Tree/Assets/Scripts/$module" -Filter "*.cs" -File
    }
    Get-Item -LiteralPath "$PSScriptRoot/Fixture.cs"
)
Add-Type -Path $sources.FullName
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$data = Get-Content -Raw -Encoding utf8 -LiteralPath "$Tree/Assets/Data/CombatConfig.json"
$config = [System.Text.Json.JsonSerializer]::Deserialize($data, [DnfPixel.Combat.CombatConfig], $options)
[F2Check.Fixture]::Replay($config) | Set-Content -LiteralPath "$Tree/trace.csv" -Encoding utf8NoBOM
