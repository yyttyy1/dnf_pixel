#requires -Version 7.4
param([Parameter(Mandatory)][string]$Work)
$ErrorActionPreference = 'Stop'
$m4 = Split-Path -Parent $PSScriptRoot
$temp = (Get-Item -LiteralPath "$PSScriptRoot/../../../tmp/m4-play-journal").FullName
$folder = Get-Item -LiteralPath $Work
if ($folder.LinkType -or $folder.Parent.FullName -ne $temp -or $folder.Name -notlike 'run-*') { throw 'Expected isolated journal folder' }
$assets = Join-Path $folder.FullName 'Project/Assets'
$probe = New-Item -ItemType Directory -Path (Join-Path $folder.FullName ('probe-' + [guid]::NewGuid().ToString('N')))
$env:TEMP = $env:TMP = $probe.FullName
$paths = @(
    foreach ($module in 'Combat','Progression','World','SoloTrial','Input') {
        Get-ChildItem -LiteralPath "$assets/Scripts/$module" -File -Filter '*.cs' |
            Where-Object Name -NotIn 'UnityKeyboardAdapter.cs','KeyBindingOverlay.cs'
    }
    foreach ($name in 'Campaign','CampaignControls','CampaignTables') {
        Get-Item -LiteralPath "$assets/Scripts/Adventure/$name.cs"
    }
    Get-Item -LiteralPath "$Work/Keyboard.cs", "$Work/Menu.cs", "$PSScriptRoot/JournalProbe.cs", "$m4/battle-join/BattlePilot.cs"
)
Add-Type -Path $paths.FullName
$route = (Get-Content -LiteralPath "$m4/journey/report.json" -Raw -Encoding UTF8 | ConvertFrom-Json).runs[0]
if ($route.template -ne 'chase' -or $route.branches -ne 'AAA') { throw 'Review reference route' }
Write-Host "Test saves: $($probe.FullName)"
[JournalProbe]::Run($probe.FullName, "$assets/Data/CombatConfig.json", $route.operations)
