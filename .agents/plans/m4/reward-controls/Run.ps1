#requires -Version 7.1
param([Parameter(Mandatory)][string]$Stage, [switch]$Candidate)
$ErrorActionPreference='Stop'
$path = Join-Path $Stage 'Assets/Scripts'
$sources = @(
    Get-ChildItem -Path "$path/Combat/*.cs", "$path/Progression/*.cs", "$path/World/*.cs", "$path/Input/*.cs" -Exclude 'UnityKeyboardAdapter.cs' -File
    Get-Item -Path "$path/Adventure/M2AdventureGame.cs", "$path/Adventure/M2AdventureHud.cs", "$path/Adventure/M3TownGame.cs", "$path/Adventure/M3TownHud.cs"
    if ($Candidate) { Get-Item -Path "$path/Adventure/RewardControls.cs" }
    Get-Item -Path "$PSScriptRoot/Host.cs", "$PSScriptRoot/Probe.cs"
)
Add-Type -Path $sources.FullName -CompilerOptions '/nowarn:0649,0414,0169'
$json = Get-Content -LiteralPath (Join-Path $PSScriptRoot '../../../../Assets/Data/CombatConfig.json') -Raw -Encoding utf8
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$config = [System.Text.Json.JsonSerializer]::Deserialize($json,[DnfPixel.Combat.CombatConfig],$options)
[Probe]::Run($config,[bool]$Candidate,(Join-Path $Stage 'test-input.json'))
