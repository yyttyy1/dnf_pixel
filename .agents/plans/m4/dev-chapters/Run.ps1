#requires -Version 7.4
$ErrorActionPreference = 'Stop'
$tree = Get-Item -LiteralPath (Get-Location).Path
if ($tree.Parent.FullName -ne $PSScriptRoot -or $tree.Name -notlike 'run-*' -or $tree.LinkType) { throw 'Use verify.py' }
$files = @(
    foreach ($module in 'Combat', 'World', 'Progression', 'Input', 'SoloTrial') {
        Get-ChildItem -LiteralPath "Assets/Scripts/$module" -Filter '*.cs' -File
    }
    Get-Item -LiteralPath 'BattlePilot.cs', "$PSScriptRoot/PracticeTests.cs"
)
Add-Type -Path $files.FullName -CompilerOptions '/define:DEVELOPMENT_BUILD'
$settings = [System.Text.Json.JsonSerializerOptions]::new()
$settings.IncludeFields = $true
$json = Get-Content -LiteralPath 'Assets/Data/CombatConfig.json' -Raw -Encoding utf8
[PracticeTests]::Run([System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $settings))
