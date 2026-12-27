$ErrorActionPreference = 'Stop'
$src = 'Assets/Campaign/Runtime'
$files = @(
    foreach ($part in 'Combat','Progression','World','SoloTrial','Input') {
        Get-ChildItem -LiteralPath "$src/$part" -Filter '*.cs' -File | Where-Object { $_.Name -notin 'UnityKeyboardAdapter.cs','KeyBindingOverlay.cs','MenuKeys.cs' }
    }
    foreach ($unit in 'Campaign','CampaignControls','CampaignTown','CampaignTables','WorldDriver','TownMotion','TownWalkV02','CampaignSignals','CampaignPreferences','SettingsSession','CampaignMixer','SoundBank') {
        Get-Item -LiteralPath "$src/Adventure/$unit.cs"
    }
    foreach ($unit in 'boss1/GateBellFight','j01/WhiteStoneTrail','j09/TownRumors','roster/CharacterRoster','story/StoryBook','finale/SummitPass','finale/Homecoming') {
        Get-Item -LiteralPath "$src/Features/$unit.cs"
    }
    Get-Item -LiteralPath 'TrialInputs.cs',"$PSScriptRoot/Rules.cs"
)
Add-Type -Path $files.FullName -CompilerOptions '/nowarn:0649,0414'
[DnfPixel.Adventure.M4Game]::CheckRules((Get-Location).Path)
