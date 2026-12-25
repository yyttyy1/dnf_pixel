#requires -Version 7.1
$ErrorActionPreference='Stop'
$bundle=Split-Path -Parent $PSScriptRoot
$root=(Resolve-Path "$bundle/../../../../..").Path
$upstream="$root/.agents/plans/m4/reward-controls"
$staged="$upstream/working/Assets/Scripts"
$checks="$bundle/checks"
New-Item -Path $checks -ItemType Directory -Force | Out-Null
$sources=@(
    Get-ChildItem -Path "$root/Assets/Scripts/Combat/*.cs","$root/Assets/Scripts/World/*.cs","$root/Assets/Scripts/Progression/*.cs","$root/Assets/Scripts/Input/*.cs" -Exclude 'AdventureSession.cs','UnityKeyboardAdapter.cs' -File
    Get-ChildItem -Path "$staged/Adventure/*.cs" -File
    Get-Item -Path "$staged/Progression/AdventureSession.cs","$upstream/Host.cs","$upstream/Probe.cs","$PSScriptRoot/Events.cs"
)
Add-Type -Path $sources.FullName -CompilerOptions '/nowarn:0649,0414,0169'
$json=Get-Content -LiteralPath "$root/Assets/Data/CombatConfig.json" -Raw -Encoding utf8
$options=[System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields=$true
$cfg=[System.Text.Json.JsonSerializer]::Deserialize($json,[DnfPixel.Combat.CombatConfig],$options)
