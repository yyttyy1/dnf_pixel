#requires -Version 7.4
param([Parameter(Mandatory)][string]$Probe)
$ErrorActionPreference = 'Stop'
$m4 = Split-Path $PSScriptRoot -Parent
$tmp = Get-Item -LiteralPath "$PSScriptRoot/../../../tmp"
$work = Get-Item -LiteralPath "$($tmp.FullName)/m4-play-town-actions"
$run = Get-Item -LiteralPath $Probe
if ($tmp.LinkType -or $work.LinkType -or $run.LinkType -or $run.Parent.FullName -ne $work.FullName -or
    $run.Name -cnotmatch '^run-[a-f0-9]{32}$') { throw 'Private probe folder required' }
$env:TEMP = $env:TMP = $run.FullName
$assets = "$($run.FullName)/Project/Assets"
$paths = @(
    foreach ($module in 'Combat','Progression','World','SoloTrial','Input') {
        Get-ChildItem -LiteralPath "$assets/Scripts/$module" -File -Filter '*.cs' |
            Where-Object Name -NotIn 'UnityKeyboardAdapter.cs','KeyBindingOverlay.cs'
    }
    foreach ($script in 'Campaign','CampaignControls','CampaignTables','CampaignTown') {
        Get-Item -LiteralPath "$assets/Scripts/Adventure/$script.cs"
    }
    Get-Item -LiteralPath "$m4/battle-join/BattlePilot.cs"
    Get-Item -LiteralPath "$PSScriptRoot/TownProbe.cs"
)
$route = (Get-Content -LiteralPath "$m4/journey/report.json" -Raw -Encoding UTF8 | ConvertFrom-Json).runs[0]
if ($route.template -ne 'chase' -or $route.branches -ne 'AAA') { throw 'Review reference route' }
Add-Type -Path $paths.FullName -CompilerOptions '/nowarn:0649'
[TownProbe]::Run($run.FullName, "$assets/Data/CombatConfig.json", $route.operations)
