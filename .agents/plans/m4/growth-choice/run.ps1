#requires -Version 7.4
param([string]$Tree, [switch]$Play)
$ErrorActionPreference='Stop'
if ((Split-Path $Tree -Parent) -ne $PSScriptRoot -or (Split-Path $Tree -Leaf) -notlike 'run-*') {throw 'Private run required'}
$files = @(foreach ($m in 'Combat','Progression','World','Input','SoloTrial') { Get-ChildItem -LiteralPath "$Tree/Assets/Scripts/$m" -File -Filter '*.cs' }
    Get-Item -LiteralPath "$PSScriptRoot/TidePractice.cs")
Add-Type -Path $files.FullName
$opt=[System.Text.Json.JsonSerializerOptions]::new()
$opt.IncludeFields=$true
$cfg=[System.Text.Json.JsonSerializer]::Deserialize([IO.File]::ReadAllText("$Tree/Assets/Data/CombatConfig.json"),[DnfPixel.Combat.CombatConfig],$opt)
$stops=[System.Text.Json.JsonSerializer]::Deserialize([IO.File]::ReadAllText("$Tree/stops.json"),[TidePractice+Stop[]],$opt)
if ($Play) { [TidePractice]::Play($cfg,$stops[0]) }
else { [IO.File]::WriteAllText("$Tree/score.json", [System.Text.Json.JsonSerializer]::Serialize([TidePractice]::Check($cfg,$stops),$opt)) }
