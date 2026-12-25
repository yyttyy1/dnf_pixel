#requires -Version 7.4
param([Parameter(Mandatory)][string] $Folder)
$ErrorActionPreference = 'Stop'
$m4 = Split-Path $PSScriptRoot -Parent
$work = Get-Item -LiteralPath "$PSScriptRoot/../../../tmp/m4-play-trial-cues"
$run = Get-Item -LiteralPath $Folder
if ($work.LinkType -or $run.LinkType -or $run.Parent.FullName -ne $work.FullName -or $run.Name -notlike 'run-*' -or
    (Test-Path -LiteralPath "$run/save.json")) { throw 'Use verify.py to make a fresh private copy' }
$scripts = "$run/Project/Assets/Scripts"
$paths = @(
    foreach ($module in 'Combat','Progression','World','SoloTrial','Input') {
        Get-ChildItem -LiteralPath "$scripts/$module" -File -Filter '*.cs' |
            Where-Object Name -NotIn 'UnityKeyboardAdapter.cs','KeyBindingOverlay.cs'
    }
    foreach ($script in 'Campaign','CampaignControls','CampaignTables','TrialCues','TrialCueHud') {
        Get-Item -LiteralPath "$scripts/Adventure/$script.cs"
    }
    Get-Item -LiteralPath "$m4/battle-join/BattlePilot.cs", "$PSScriptRoot/TrialCueProbe.cs"
    Get-Item -LiteralPath "$run/Journey.cs", "$run/TrialInputs.cs", "$run/Headless.cs"
)
$route = (Get-Content -LiteralPath "$m4/journey/report.json" -Raw -Encoding UTF8 | ConvertFrom-Json).runs[0]
if ($route.template -ne 'chase' -or $route.branches -ne 'AAA' -or $route.checkpoints.Count -ne 36) { throw 'Review route' }
Add-Type -Path $paths.FullName -CompilerOptions '/nowarn:0649'
[CampaignProbe]::Run($run.FullName, "$run/config.json", $route.operations, $route.checkpoints.level)
