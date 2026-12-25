#requires -Version 7.4
param([string]$Work)
$ErrorActionPreference = 'Stop'
$assets = Join-Path $Work 'Project/Assets'
$sources = @(
    foreach ($module in 'Combat','Progression','World','SoloTrial','Input') {
        Get-ChildItem -LiteralPath "$assets/Scripts/$module" -File -Filter '*.cs' |
            Where-Object Name -NotIn 'UnityKeyboardAdapter.cs','KeyBindingOverlay.cs'
    }
    foreach ($name in 'Campaign','CampaignControls','CampaignTables','CampaignTown','TownWalkV02','TownMotion','WorldDriver','CampaignGm','GmPreview','GmHud') {
        Get-Item -LiteralPath "$assets/Scripts/Adventure/$name.cs"
    }
    Get-Item -LiteralPath "$PSScriptRoot/../battle-join/BattlePilot.cs","$PSScriptRoot/GmProbe.cs","$Work/UiProbe.cs"
)
Add-Type -Path $sources.FullName -CompilerOptions '/nowarn:0649','/define:DEVELOPMENT_BUILD'
[GmProbe]::Run($assets)
