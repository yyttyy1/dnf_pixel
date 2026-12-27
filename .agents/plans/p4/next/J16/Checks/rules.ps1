#requires -Version 7.4
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
if ((Get-Location).Path -ne $PSScriptRoot -or (Split-Path (Split-Path $PSScriptRoot -Parent) -Leaf) -ne 'p4-j16-checks') {
    throw 'Use run.py to create an isolated working copy first'
}
$src = 'Project/Assets/Campaign/Runtime'
$files = @(
    foreach ($part in 'Combat','Progression','World','SoloTrial','Input') {
        Get-ChildItem -LiteralPath "$src/$part" -Filter '*.cs' -File | Where-Object { $_.Name -notin 'UnityKeyboardAdapter.cs','KeyBindingOverlay.cs','MenuKeys.cs' }
    }
    foreach ($unit in 'Campaign','CampaignControls','CampaignTown','CampaignTables','WorldDriver','TownMotion','TownWalkV02','CampaignSignals','CampaignPreferences','SettingsSession','CampaignMixer','SoundBank','EchoEncounter','EchoCampaign') {
        Get-Item -LiteralPath "$src/Adventure/$unit.cs"
    }
    foreach ($unit in 'boss1/GateBellFight','j01/WhiteStoneTrail','j09/TownRumors','story/StoryBook','finale/SummitPass','finale/Homecoming') {
        Get-Item -LiteralPath "$src/Features/$unit.cs"
    }
    Get-Item -LiteralPath 'TrialInputs.cs','BattlePilot.cs','Check.cs'
)
Get-FileHash -LiteralPath $files.FullName | Select-Object Path,Hash | ConvertTo-Json | Set-Content -LiteralPath 'compiled.json' -Encoding UTF8
Add-Type -Path $files.FullName -CompilerOptions '/nowarn:0649,0414'
$route = (Get-Content -Encoding UTF8 -Raw -LiteralPath 'route.json' | ConvertFrom-Json).runs[0]
if ($route.template -ne 'chase' -or $route.preset -ne 'build_a' -or $route.branches -ne 'AAA' -or $route.checkpoints.Count -ne 36) {throw 'Unexpected replay plan'}
$profile = (New-Item -ItemType Directory -Path 'synthetic').FullName
[DnfPixel.Adventure.M4Game]::CheckJourney($profile,$route.operations,$route.checkpoints.key,$route.checkpoints.level,$route.checkpoints.xp)
