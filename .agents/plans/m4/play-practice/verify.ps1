#requires -Version 7.4
param([Parameter(Mandatory=$true)][string]$Project)
$ErrorActionPreference = 'Stop'
$m4 = Split-Path $PSScriptRoot -Parent
$temp = (Get-Item -LiteralPath "$PSScriptRoot/../../../tmp").FullName
$assets = (Get-Item -LiteralPath "$Project/Assets").FullName
if (!$assets.StartsWith("$temp\m4-") -or $assets -match 'm4-(join-review|unity-join)\\') { throw 'Expected private test project' }
$dir = Join-Path $temp 'm4-play-practice'
if ((Get-Item -LiteralPath $dir -ErrorAction SilentlyContinue).LinkType) { throw 'No linked work directory' }
$probe = New-Item -ItemType Directory -Path (Join-Path $dir ('probe-' + [guid]::NewGuid().ToString('N')))
$env:TEMP = $env:TMP = $probe.FullName
$paths = @(
    foreach ($module in 'Combat','Progression','World','SoloTrial','Input') {
        Get-ChildItem -LiteralPath "$assets/Scripts/$module" -File -Filter '*.cs' |
            Where-Object Name -NotIn 'UnityKeyboardAdapter.cs','KeyBindingOverlay.cs'
    }
    foreach ($name in 'Campaign','CampaignControls','CampaignTables') {
        Get-Item -LiteralPath "$assets/Scripts/Adventure/$name.cs"
    }
    Get-Item -LiteralPath "$PSScriptRoot/PracticeProbe.cs", "$m4/battle-join/BattlePilot.cs"
)
Add-Type -Path $paths.FullName
$route = (Get-Content -LiteralPath "$m4/journey/report.json" -Raw -Encoding UTF8 | ConvertFrom-Json).runs[0]
if ($route.template -ne 'chase' -or $route.branches -ne 'AAA') { throw 'Review reference route' }
Write-Host "Probe folder: $($probe.FullName)"
[PracticeProbe]::Run($probe.FullName, "$assets/Data/CombatConfig.json", $route.operations)
