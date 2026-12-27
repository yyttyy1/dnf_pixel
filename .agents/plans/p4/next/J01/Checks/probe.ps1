#requires -Version 7.4
param([Parameter(Mandatory)][string] $CasePath)
$ErrorActionPreference = 'Stop'
$assets = Join-Path $CasePath 'Assets'
$scripts = Join-Path $assets 'Campaign/Runtime'
$files = @(
    foreach ($part in 'Combat','Progression','World','SoloTrial','Input') {
        Get-ChildItem -LiteralPath "$scripts/$part" -File -Filter '*.cs' |
            Where-Object Name -NotIn 'UnityKeyboardAdapter.cs','KeyBindingOverlay.cs','MenuKeys.cs'
    }
    foreach ($name in 'Campaign','CampaignTables','CampaignControls','CampaignTown','WorldDriver','TownMotion','TownWalkV02','CampaignSignals','CampaignPreferences','SettingsSession','CampaignMixer','SoundBank') {
        Get-Item -LiteralPath "$scripts/Adventure/$name.cs"
    }
    Get-ChildItem -LiteralPath $scripts -Recurse -Filter 'GateBellFight.cs' | Where-Object {$_.Directory.Name -ne 'Combat'}
    Get-Item -LiteralPath "$scripts/Features/guide/GuidePath.cs","$scripts/Features/j01/WhiteStoneTrail.cs",
        "$CasePath/.agents/plans/m4/battle-join/BattlePilot.cs","$CasePath/Callbacks.cs","$PSScriptRoot/TrailProbe.cs"
)
Add-Type -Path $files.FullName -CompilerOptions '/nowarn:0649,0414'
[TrailProbe]::Run($CasePath,$assets)
