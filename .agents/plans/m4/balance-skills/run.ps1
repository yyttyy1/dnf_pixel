#requires -Version 7.4
param([Parameter(Mandatory)][string]$Tree)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath $Tree).Path
if ((Split-Path $root -Parent) -ne $PSScriptRoot -or (Split-Path $root -Leaf) -notlike 'run-*') {
    throw 'Expected a private run under balance-skills.'
}
$files = @(
    foreach ($module in 'Combat', 'Progression', 'World', 'Input', 'SoloTrial') {
        Get-ChildItem -LiteralPath "$root/Assets/Scripts/$module" -File -Filter '*.cs'
    }
    Get-Item -LiteralPath "$PSScriptRoot/SkillProbe.cs"
)
Add-Type -Path $files.FullName
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$raw = Get-Content -Raw -Encoding utf8 -LiteralPath "$root/Assets/Data/CombatConfig.json"
$cfg = [System.Text.Json.JsonSerializer]::Deserialize($raw, [DnfPixel.Combat.CombatConfig], $options)
$result = [SkillProbe]::Run($cfg)
[System.IO.File]::WriteAllText("$root/probe.json", [System.Text.Json.JsonSerializer]::Serialize($result, $options))
